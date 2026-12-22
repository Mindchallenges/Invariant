Architecture overview
=====================

``invariant`` turns agent-workflow discipline from prose the model is asked to
remember into state a script owns. See :need:`DEC_ADR_001` for why.

This document is the authoritative map of the components and their
dependencies. Per the library's own docs-first rule, read it before changing
code, and update it when a structural relationship changes.

Layers
------

invariant's packages fall into the four clean-architecture layers, innermost
first (ADR-032 ruling 11, :need:`DEC_ADR_032_D12`). An inner layer never
imports an outer one.

.. list-table::
   :header-rows: 1
   :widths: 25 35 40

   * - Layer
     - Packages
     - Holds
   * - Entities
     - ``src/invariant/core/``
     - the host-agnostic engine: models, schemas, rules and their pure
       functions
   * - Use Cases
     - ``src/invariant/domains/``
     - the state domains, each owning one lifecycle or set of effects
   * - Interface Adapters
     - ``src/invariant/adapters/``, ``src/invariant/hosts/``
     - ecosystem knowledge and agent-host bindings
   * - Frameworks & Drivers
     - ``src/invariant/oracle/``, ``src/invariant/cli/``
     - the entry point and composition root, and the machine-wide oracle
       (all of ``oracle/``, chain included)

The guidelines ruleset (``docs/guidelines/ruleset.yaml``) holds the same map
in its ``layers`` block. From it the engine derives one direction rule per
inner layer, ``layers.<id>-depends-inward``, checked on the ``imports``
engine by ``guidelines.mechanical_clean``. The inward-pointing imports that
existed when the map was adopted are recorded in the ratchet baseline
(``docs/guidelines/baseline.txt``, :need:`DEC_ADR_032_I1B`), so they pass
and a new one blocks. They are paid down by the Boy-Scout rule, chiefly by
moving the adapter seam inward behind an injected interface. The ruleset's
two oracle bans stay rules of their own beside the derived ones.
``src/invariant/data/`` holds data files rather than code, and the
package's root modules (``__init__``, ``__main__``) sit in no layer. The
diagram below draws the components package by package.

The same ruleset's ``plugins`` block (ADR-033, :need:`DEC_ADR_033_I7`) maps
each top-level command group as a plug-in, its id the command's name
(ruling 25). ``cli/main.py`` is host, the composition root and the presence
registry: its parser names the groups, and the map must name the same ones.
A plug-in's paths are the modules only its group uses, read strictly over
the import graph (today ``oracle/tui.py`` for ``oracle``), and the home its
code moves to, ``src/invariant/cli/commands/<id>/``, whose ``__init__.py``
is the entry the composition root will import. ``configure`` is the first
group whose code is there (ADR-017 ruling 14, :need:`DEC_ADR_017_I3`): the
questionnaire engine, which ``init`` requires. ``pipeline``'s ``build``
and ``lint`` handlers are the second (ADR-041 D11, :need:`DEC_ADR_041_I1`,
:need:`DEC_ADR_041_I2`): they import no host code, and the composition root
injects what they run. Every other module, ``core/`` and
``domains/`` included, is shared and so host. The host names no plug-in SDK
yet, so a plug-in may import no host code. The findings of the rules derived
from the map that existed when it was adopted are baselined like the layer
findings; ``tests/test_plugin_removal.py`` proves each group removable
(``absent``, ``locked``), ``configure``, which ``init`` requires, buildable
with its command off (``resolved``, :need:`DEC_ADR_033_D28`), and the host
without any (``empty``). Moving each
group into its home is backlog work, paid down by the Boy-Scout rule.

.. mermaid::

   graph TD
       subgraph host["hosts/ — agent-host adapters"]
           CC[claude_code]
           CCTEL[claude_code_telemetry]
           CCLAUNCH[claude_code_launch]
           CCTABS["terminal_tabs: TerminalTabs, Terminal.app's arm and close by tty (ADR-031 D16); open_window, a new window running one line (ADR-042 D4, inc 5)"]
           CCTMUX["tmux: TmuxLauncher, TmuxTyper, TmuxReader, invariant-named sessions (ADR-042 D3, inc 4); TmuxProgram, doctor's probe and init's install (D6, inc 7); TmuxPanes as the scan's WindowProbe, attach (D4, inc 5); TmuxSessions as the reaper's ReapWindows (D5, inc 6)"]
           CCBREW["homebrew: Homebrew, brew on PATH and brew install (ADR-042 D6, inc 7)"]
           CCWIRE["claude_code_wiring: wiring_plan, receipt (ADR-014 D11)"]
           CCASSETS["assets: the managed-asset format and its one classifier"]
           CCUSAGE["claude_code_usage: the status line's plan_usage, its install (ADR-027 ruling 10)"]
           CCTALK["claude_code_talk: SessionTalk, a window's conversation read fail closed, tool lines (ADR-029 inc 1, 2)"]
       end

       subgraph cli["cli/ — entrypoint"]
           CLI[invariant CLI]
           CREPLAY["conformance replay"]
           CONBOARD["onboarding: init's docs offers, the home's store placed, the plan (ADR-016 D4, D5; ADR-020 D1); the launch host's program offered, ProgramProbe, ProgramInstall (ADR-042 D6, inc 7)"]
           CPROMPTS["prompts (ADR-016 D4)"]
           CCONFIG["configure: asks a questionnaire run (ADR-017 D2, D3)"]
           CPIPEPLUG["commands/pipeline: pipeline build's and pipeline lint's handlers, the pipeline plug-in (ADR-041 D1, D5, D11)"]
           CMIGRATE["migrate: store migrate's sequence (ADR-014 D12, inc 7a, 7b)"]
           CSIGNEDE["signed_entries: CliEntryModels, an entry's model signed (ADR-037 D23, D28)"]
       end

       subgraph oracle["oracle/ — machine-wide view (ADR-007)"]
           OHOME[home]
           OINDEX[index]
           OATTN[attention]
           OSCAN[scan]
           OSIG["signals / recommend"]
           OWATCH[watcher]
           OGATES[gates]
           ONOTIFY[notify]
           OLAUNCHD[launchd]
           ODASH[dashboard]
           OACT[actions]
           OTUI["tui (Textual)"]
           OWEB["web (ADR-008)"]
           OPAGE[webpage]
           OPANEL["panel (IDEA_027): groups, words, the chain's cards and screen"]
           OWACT[webactions]
           OWSVC[webservice]
           OTLS["tls (IDEA_026)"]
           ODEV[devices]
           OCLOSE["closehost (IDEA_027 inc 6)"]
           OCHAIN["chain: decide, what runs next (ADR-027 D3, D12)"]
           OCHAINSTEP["chainstep: the ledger, follow, the usage hold, release (ADR-027); since ADR-038 inc 2 no start, no pause, no nudge: the waiting window's line, the health check, the crash resume; since BUG_201 the lost job retrieved or said stuck, unfollowed entries settled, an idle chain's next work started (ADR-038 ruling 16)"]
           OSTART["startsession: start-session's facts and refusals (ADR-009 D16); open_windows, job_window (ADR-038 D18)"]
           OSTARTPOLICY["startpolicy: what follows from who made a chained start, one table entry a starter (ADR-038 D21)"]
           OUSAGE["usage: the plan_usage fact, its file, the hold (ADR-027 ruling 10)"]
           OCHAINVIEW["chainview: the chain as the phone reads it, its offers and steps (ADR-027 inc 3)"]
           OPUSH["push: web push, its key, subscriptions and notifier (ADR-027 inc 4)"]
           OTALK["talk: the SessionTalk seam, last_message, turns (ADR-029 inc 1, 2); Talker: send, stop, answer (inc 3 to 6)"]
           OPHONE["phonerules: web/phone-rules.json, every allow-always given from a phone (ADR-029 inc 6)"]
           OTDRIFT["talkdrift: NotingTalk, the seam's decorator; TalkDrift, what the page could not read (ADR-029 inc 7)"]
           OSIGN["signing: SigningPage, the Signatures section's reads and posts, a further key's approval (ADR-037 D9, D12)"]
           OREVIEWS["reviews: Reviews, the read-only port; ReviewReader, the landings and their verdicts (ADR-040 inc 3); why a landing is named (ADR-043 inc 3)"]
           OREVACT["reviewactions: Overturn… on a feed verdict, its key, offers and step (ADR-040 inc 4)"]
           OATTACH["attach: Open in Terminal, its key, offer and step, and oracle attach's lookup (ADR-042 D4, inc 5)"]
           OREAPER["reaper: ends invariant's own launched Claude once its session ended; the ReapWindows and WindowEnder ports (ADR-042 D5, inc 6)"]
       end

       subgraph core["core/ — host-agnostic engine"]
           FSM[fsm]
           STORE[store]
           MANIFEST[manifest]
           RULES[rules]
           ITEMS[items]
           MEMORY[memory]
           PRIVACY[privacy]
           STATS[stats]
           GIT[git]
           CSHELL["shell (ADR-025 D2): lex, git_options, working_directories, commands"]
           CKILLS["kills (ADR-042 D13): machine_wide, WideKill"]
           PLAN[plan]
           CSWEEP["sweep (ADR-010)"]
           CONF["conformance (ADR-012 D11)"]
           CGUIDE["guidelines (ADR-012 D3)"]
           CFIND["findings (ADR-012 D4, A3.3)"]
           CVERD["verdicts (ADR-012 D5, A4.1 to A4.7)"]
           CAGENTS["agents (ADR-012 D8, D9, A6.2, A6.3, A7.1)"]
           CHOME["home (ADR-014 D3)"]
           CIDENT["identity (ADR-014 D4)"]
           CSTORES["stores (ADR-014 D2)"]
           CDOCLOCK["doclock (ADR-014 D5, inc 4a, 4b)"]
           CSYNC["storesync (ADR-014 D7, inc 5a; the push, D8)"]
           CSCAN["storescan (ADR-014 D8, inc 6)"]
           CSTOREMIG["storemigrate (ADR-014 D12, inc 7a, 7b): plans, history, marker"]
           CDOCFMT["docformat (ADR-016 D1): markdown, rst"]
           CNEEDS["needs (ADR-018 D2, D3, D5, D6)"]
           CMDCONV["mdconvert (ADR-018 D14)"]
           CQUEST["questionnaire (ADR-017 D1, D2)"]
           CSTEPS["steps (ADR-021 D1 to D4): declarations, the record"]
           CRULINGS["rulings (ADR-021 D6 to D8): loosenings, the in-place write"]
           CQUEUE["queue (ADR-027 D2, D10): the record, its edits"]
           CSIGNING["signing (ADR-037 D5): Confirmation, the digest, the challenge, the CBOR and WebAuthn checks"]
           CSIGNSTORE["signingstore (ADR-037 D8): SigningHome, RulingLog"]
           CMODELLINE["modelline (ADR-037 D22): ModelLine, the model ladder and the minimum"]
           CPYDEPS["pydeps (ADR-007 D20): the probe, the requirement reader, DependencyCheck"]
           CBUILDS["builds (ADR-041 D1): Arming, the build record, BuildAnswer"]
           CLINTS["lints (ADR-041 D5): the lint record, LintAnswer"]
       end

       subgraph domains["domains/ — the ten state domains"]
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
       end

       subgraph adapters["adapters/ — ecosystem knowledge"]
           GENERIC[generic]
           SWIFT[swift_xcode]
           PY[python]
           NODE[node]
           DART["dart / flutter (ADR-019)"]
           SPHINX["sphinx (ADR-015 D1)"]
       end

       subgraph data["shipped data"]
           METH[methodologies/*.yaml]
           PROF[profiles/*.yaml]
           AGENTS["agents/*.md (host-neutral sources)"]
           SCAFFOLD["scaffold/sphinx: the docs starter's templates"]
           CONFDATA["conformance/*/"]
           QCAT["questionnaire/catalogue.yaml"]
       end

       CC --> CLI
       CC --> PLAN
       CC --> RULES
       CC -. reads the claim token named by .-> CCLAUNCH
       CC -- "subagent_model: the audit's one bounded read" --> CCTEL
       CC -- "plan_assets: every install, doctor, uninstall" --> CCASSETS
       CC -- "wiring_plan(repo or local), the receipt, the exclude lines, drift" --> CCWIRE
       CCWIRE -- "common_dir: the clone's info/exclude" --> GIT
       CC -- "main_checkout: the receipt's root" --> GIT
       CC -- "working_directories: a shell call's proof of place (ADR-025 D1)" --> CSHELL
       CLI -. "session isolate --execute renders local wiring into the worktree through" .-> CC
       CLI --> SESSION
       CLI --> PIPELINE
       CLI --> WORKITEM
       CLI --> MEMDOMAIN
       CLI --> STATSDOMAIN
       CLI -- "injects adapter_for, an ecosystem's adapter (ADR-041 inc 3)" --> SWEEPD
       CLI --> RULES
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
       OWATCH --> OSCAN
       OWATCH --> OSIG
       OWATCH --> OINDEX
       OWATCH --> ONOTIFY
       CLI --> OGATES
       OWATCH --> OGATES
       OGATES --> OSCAN
       OGATES --> PIPELINE
       OGATES --> SESSION
       OGATES --> STORE
       OGATES --> MANIFEST
       OGATES --> RULES
       OGATES --> GIT
       OGATES -- reads turn_state --> OSIG
       OSIG -. reads the GateReport shape of .-> OGATES
       CLI --> OLAUNCHD
       CLI -. imports only inside oracle tui .-> OTUI
       CLI --> ODASH
       CLI --> OACT
       CLI -. injects without_host_markers and the handoff launcher .-> CCLAUNCH
       OTUI --> ODASH
       OTUI --> OACT
       ODASH --> OWATCH
       ODASH --> OSIG
       ODASH --> OSCAN
       OACT --> OSIG
       CLI --> OWEB
       CLI --> ODEV
       OWEB --> ODASH
       OWEB --> ODEV
       OWEB --> OPAGE
       OWEB --> OSCAN
       OWEB --> OWATCH
       OPAGE --> OWATCH
       ODEV --> OINDEX
       ODEV --> OHOME
       OWEB --> OWACT
       OWEB --> OSIG
       OWACT --> OACT
       OWACT --> ODEV
       OWACT --> OSCAN
       OWACT --> OSIG
       OWACT --> OHOME
       CLI --> OWSVC
       OLAUNCHD -. its second plist runs oracle web --wait .-> OWSVC
       OWSVC --> OWEB
       OWSVC --> ODEV
       OWSVC --> OWACT
       OWSVC --> OSCAN
       OWSVC --> OINDEX
       CLI --> OTLS
       OWSVC --> OTLS
       OTLS --> OWEB
       OTLS --> OHOME
       CLI -- close-host and the handoff closer --> OCLOSE
       CLI -- "session next: successor, the hand-over's choice and limits (ADR-038 inc 1)" --> OCHAIN
       CLI -- "session next: settled_inputs, the queue as its own start leaves it, no lock and no write (ADR-038 D15); session_start, session_launched, session_bound, session_failed under locks/chain.lock (ADR-038 inc 1)" --> OCHAINSTEP
       CLI -- "session next: typist, one line into the finished window (ADR-038 inc 1)" --> OTALK
       CLI -- "session next: add_continuation, begin, mark; queue prune --triage (ADR-038 inc 1)" --> QUEUED
       OCLOSE --> OSCAN
       CLI -. injects the record reader, ps, SIGTERM and the Terminal tab closer from .-> CCLAUNCH
       CLI -. injects TerminalTabs into plan_launch, and the self-closing reader and tab close from .-> CCTABS
       CCTABS -- run_tab_script, parent_process, process_environment --> CCLAUNCH
       CLI -. "injects TmuxLauncher by host.launch (LAUNCH_HOSTS), and TmuxTyper and TmuxReader in front of Terminal's (ADR-042 inc 4); TmuxProgram as the tmux entry's program (inc 7)" .-> CCTMUX
       CLI -- "oracle attach: TmuxPanes.named, attach with Terminal's open_window handed in (ADR-042 inc 5)" --> CCTMUX
       CLI -- "open_window, handed to tmux.attach (ADR-042 inc 5)" --> CCTABS
       CLI -. "injects TmuxPanes as the WindowProbe of ScanCache (ADR-042 inc 5)" .-> OSCAN
       CLI -- "oracle attach: find, the window a session or host names (ADR-042 inc 5)" --> OATTACH
       CCTMUX -- "LaunchPlan, LAUNCH_UNSET, NAMED_KEYS, MOVE_KEYS, is_tty_name" --> CCLAUNCH
       CLI -. "injects Homebrew into TmuxProgram, LaunchHost.program, for doctor's tmux row and init's offer (ADR-042 inc 7)" .-> CCBREW
       CCLAUNCH --> CCTEL
       OATTN --> STORE
       OINDEX --> STORE
       OINDEX --> MANIFEST
       OINDEX --> GIT
       OSIG --> OSCAN
       OSCAN --> OINDEX
       OSCAN --> OATTN
       OSCAN --> SESSION
       OSCAN --> PIPELINE
       OSCAN --> STORE
       OSCAN --> MANIFEST
       OSCAN --> FSM
       OSCAN --> GIT
       CLI -- "queue add, list, remove, move" --> QUEUED
       QUEUED -- "read_queue, editing: the record under its lock; rank_key, ranks_after: a session's entry by rank (ADR-031 inc 3)" --> CQUEUE
       QUEUED -- "get, machine: a work-item ref names an open item" --> WORKITEM
       QUEUED -- "vet_line: the ref and the brief, as a handoff note" --> SESSION
       CQUEUE -- "lock, write: the state root's lock, an atomic replace" --> STORE
       CQUEUE -- "main_checkout, toplevel: one queue per project" --> GIT
       CLI -- "commit_paths: the data store's queue committer, wrapped and injected (ADR-035 D3, D6, inc 2)" --> CSTORES
       CLI -. "injects RecordCommitter into: the store committer for a queue in a data store, else NoCommit (ADR-035 inc 2); and the QueueHome factory, asked under the lock (ADR-035 D7, inc 4)" .-> QUEUED
       QUEUED -- "RecordCommitter, NoCommit (ADR-036 D2)" --> RECCOMMIT
       WORKITEM -- "RecordCommitter, NoCommit: a write's commit (ADR-036 D2)" --> RECCOMMIT
       CLI -. "injects into item writes: CheckoutCommitter (core/git.commit_changed) and the locks/items.lock guard where core/items.commits_on_write says so (ADR-036 D3, D4)" .-> WORKITEM
       CSTORES -- "commit_changed: commit_paths, a WRITE in a store's main checkout (ADR-035 D6, inc 2; ADR-036 D2)" --> GIT
       CLI -- "commit_changed: CheckoutCommitter, a backlog write's commit in the main checkout (ADR-036 D4)" --> GIT
       CLI -- "commits_on_write: whether item writes are committed here (ADR-036 D3)" --> ITEMS
       ITEMS -- "in_linked_worktree: commits_on_write, the main checkout only (ADR-036 D3)" --> GIT
       CLI -- "oracle next: QUEUED, the count it prints" --> CQUEUE
       CLI -- "oracle next, chain start: decide, read_inputs, by_hand" --> OCHAIN
       OCHAIN -- "read_queue, queue_path: read only" --> CQUEUE
       OCHAIN -- "ROW_SESSION: the session rows of a scan" --> OSCAN
       OCHAIN -- "ready items, read only" --> WORKITEM
       OCHAIN -- "session_end, session_brief: an ended session's record and its brief, inert store (ADR-031 inc 7)" --> SESSION
       OCHAIN -- "the oracle.chain settings and the default prompts" --> MANIFEST
       OWATCH -- "the chain step, after the alerts" --> OCHAINSTEP
       OWATCH -- "the reaper step, after the chain step (ADR-042 inc 6)" --> OREAPER
       OREAPER -- "ROW_HOST, PID_*: the orphan host rows of the tick's document" --> OSCAN
       OREAPER -- "TURN_IDLE: only an idle window" --> OSIG
       OREAPER -- "ChainSettings: oracle.chain.kill_after" --> OCHAIN
       OREAPER -- "read_ending: the ended session's record, its final landing and heartbeat, through an inert store" --> SESSION
       OREAPER -- "read_queue, queue_path: whether a queue entry names the session, read only" --> CQUEUE
       OREAPER -- "Manifest.locate: oracle.chain.end_window, the state root" --> MANIFEST
       OREAPER -- "InertStore: the session record read, nothing written" --> STORE
       CLI -. "injects TmuxSessions as ReapWindows, cli/host_close's ReapEnder as WindowEnder and AuditLog.record (ADR-042 inc 6)" .-> OREAPER
       CLI -- "_oracle_reaper: TmuxSessions (ADR-042 inc 6)" --> CCTMUX
       OCHAINSTEP -- "decide, follow's answers, stuck, the health, waiting and crash lines (ADR-038 inc 2)" --> OCHAIN
       OCHAINSTEP -- "HomeStore: oracle/chain.json under locks/chain.lock" --> OINDEX
       OCHAINSTEP -- "carried_reason; mark, requeue, after_reproduce on a queue in memory (ADR-038 D15)" --> CQUEUE
       OCHAINSTEP -- "chain notices" --> ONOTIFY
       CLI -- "fans the notifier out to the Mac and push; revoke drops a device's subscriptions" --> OPUSH
       CLI -. "injects the POST (urllib_post) into" .-> OPUSH
       OPUSH -- "a notifier behind the seam" --> ONOTIFY
       OPUSH -- "a send skips an unpaired device" --> ODEV
       OWEB -- "subscribe, unsubscribe, the key for the view" --> OPUSH
       CLI -- "oracle chain status, pause, resume, start; watch --no-chain" --> OCHAINSTEP
       CLI -. "injects ChainHands: start-session's launch, domains/queue's begin, mark, fail; start and resume carry the entry's id, whose model the CLI resolves (ADR-037 D26)" .-> OCHAINSTEP
       CLI -- "chain hands: begin, mark, fail, requeue, mirror, reproduced (inc 5); launch_model (ADR-037 D26)" --> QUEUED
       CLI -- "queue link, queue mirror (inc 5)" --> QUEUED
       QUEUED -- "mirror, and a session's add by rank: every item, the mirror states, read in the main checkout (inc 5; ADR-031 inc 3)" --> WORKITEM
       QUEUED -- "mirror: live sessions naming an item, through an inert store (inc 5)" --> SESSION
       OCHAIN -- "rank_key, BACKLOG, the reproduction's outcome words (inc 5)" --> CQUEUE
       OPANEL -- "BLIND_RUNS: the reproduction's words (inc 5)" --> CQUEUE
       CLI -- "queue render; session merge's re-render of the plan page (ADR-032 inc 6)" --> QUEUED
       QUEUED -- "render_page, plan_page, PageRefused: the plan page, written under the queue's lock (ADR-032 inc 6)" --> CQUEUE
       QUEUED -- "rst_directives: the need ids the docs project declares (ADR-032 inc 6)" --> CDOCFMT
       QUEUED -- "types_of: the need directives (ADR-032 inc 6)" --> CNEEDS
       QUEUED -- "PrivacyScanner: the page's text (ADR-032 inc 6)" --> PRIVACY
       CQUEUE -- "digest_of, managed_text, managed_state: the rules page's marker (ADR-032 inc 6)" --> CGUIDE
       CQUEUE -- "srcdir_of: the docs project in the main checkout (ADR-032 inc 6)" --> CNEEDS
       CQUEUE -- "render_lines: each open session's plan (ADR-032 inc 6)" --> PLAN
       RULES -- "docs.plan_current: plan_page, read_queue, page_standing (ADR-032 inc 6)" --> CQUEUE
       RULES -- "session.brief_accounted, docs.increments_carried: serving_session, carrier_problems, read_queue (ADR-031 inc 7)" --> CQUEUE
       QUEUED -- "serving_session, carrier_problems, INCREMENT_RE (ADR-031 inc 7)" --> CQUEUE
       CDOCLOCK -. "plan_page: the queue's data paths, imported at call time (ADR-032 inc 6)" .-> CQUEUE
       DOCSD -- "render_page, PLAN_PAGE: the starter's plan page (ADR-032 inc 6)" --> CQUEUE
       CLI -- "hook statusline: reading_from_statusline, statusline_text; hooks statusline: install_statusline" --> CCUSAGE
       CLI -- "hook statusline: record_usage; the read_usage seam; weekly_max" --> OUSAGE
       OUSAGE -- "HomeStore: oracle/usage.json" --> OINDEX
       OCHAINSTEP -- "hold, spent: the weekly-usage hold" --> OUSAGE
       OCHAINSTEP -- "turn_state's idle: an ongoing landed window's work over" --> OSIG
       OCHAINSTEP -- "open_windows; job_window: whether a job still has its window (ADR-038 D18)" --> OSTART
       OCHAINSTEP -- "policy_of: whether a start waits for its launcher, its tries, its bind bound (ADR-038 D21)" --> OSTARTPOLICY
       OWATCH -- "lost_jobs, handed to assess (ADR-038 D22)" --> OCHAINSTEP
       CLI -. "injects the plan_usage reader, the Terminal typer (nudge: the waiting and health lines), close-host's close, the crash resume (claude --resume) and the fresh look before it (scan_all, assess) into ChainHands" .-> OCHAINSTEP
       CLI -- "oracle chain greenlight, yield (stall and ruling-21 verbs withdrawn, ADR-038 inc 2)" --> OCHAINSTEP
       CLI -. "injects TerminalTyper from" .-> CCLAUNCH
       CLI -. "injects ChainReader: the plan_usage reader and chain.weekly_usage_max" .-> OWACT
       OWACT -- "read, derive: the chain's offers and the argv an action runs" --> OCHAINVIEW
       OWEB -- "view: the panel's groups, cards and screens" --> OPANEL
       OWACT -- "confirm and result words" --> OPANEL
       OPANEL -- "the action names: the chain's cards, line and screen words" --> OCHAINVIEW
       OWEB -- "excerpts: each live window's last message, read for the view (ADR-029 inc 1); /api/session: read_turns, cursor, offered (inc 2)" --> OTALK
       OTALK -- "an always's rule, recorded (ADR-029 inc 6)" --> OPHONE
       OWEB -- "/api/rules, /api/rules/remove (ADR-029 inc 6)" --> OPHONE
       CLI -- "oracle web rules, rules remove; revoke's listing (ADR-029 inc 6)" --> OPHONE
       CLI -- "wraps the SessionTalk in NotingTalk; TalkDrift's report to the loop (ADR-029 inc 7)" --> OTDRIFT
       OTDRIFT -- "implements SessionTalk; an Unreadable's reason and version (ADR-029 inc 7)" --> OTALK
       CLI -. "injects SessionTalk (_oracle_talk: ClaudeCodeTalk) from" .-> CCTALK
       CCTALK -- "scan_tail, parse_timestamp: the tail reader" --> CCTEL
       OCHAINVIEW -- "read_ledger: oracle/chain.json, without its lock" --> OCHAINSTEP
       OCHAINVIEW -- "read_queue, queue_path: read only" --> CQUEUE
       OCHAINVIEW -- "hold, spent: the weekly-usage hold" --> OUSAGE
       OCHAINVIEW -- "STUCK, STUCK_REPORTED: the stuck sessions in the read (ADR-038 inc 2)" --> OSIG
       OCHAIN -- "STUCK_REPORTS: a stuck session's reason in one at a time (ADR-038 inc 2)" --> OSIG
       OCHAINVIEW -- "a backlog proposal's title, read only" --> WORKITEM
       CLI -- "_confirmed: a ruling's request, push and wait; guidelines signer add (ADR-037 D1, D2)" --> SIGNDOM
       CLI -. "injects SigningHome, RulingLog, the notifier, the clock and the sleep into (ADR-037 D6)" .-> SIGNDOM
       CLI -- "Confirmation, Signer: the planned confirmation, the signers (ADR-037 D5)" --> CSIGNING
       CLI -- "SigningHome, RulingLog (ADR-037 D8)" --> CSIGNSTORE
       CLI -- "load_user_config's signing block; add_signer (ADR-037 D2); revoke_signer, revoked_of (ADR-037 D13)" --> CHOME
       CLI -- "doctor's signers and signing requests rows: open_requests, registrations (ADR-037 D14)" --> CSIGNSTORE
       SIGNDOM -- "challenge, verify_assertion, SignedRecord (ADR-037 D5); Registration, the approval's challenge (ADR-037 D12)" --> CSIGNING
       OSIGN -- "SignerApproval: a further key approved by a signature of its name's key (ADR-037 D12)" --> SIGNDOM
       CSIGNSTORE -- "Confirmation, SignedRecord: what a request and a record hold" --> CSIGNING
       CSIGNSTORE -- "JsonStore: owner-only files under locks/signing.lock" --> STORE
       CSIGNSTORE -- "invariant_home: <home>/signing/" --> CHOME
       OWEB -- "/api/signing/register, /api/signing/sign, /api/signing/approve, /api/signing/decline; the Signatures view (ADR-037 D9, D15, D30)" --> OSIGN
       OSIGN -- "read_registration, verify_assertion, challenge" --> CSIGNING
       OSIGN -- "requests, registrations, challenges, signatures; the spent nonces (ADR-037 D12)" --> CSIGNSTORE
       OSIGN -- "load_user_config: the signers and the revoked keys" --> CHOME
       CLI -- "oracle web hands the page its SigningPage, the signer writer (add_signer) and the audit (ADR-037 D9, D12)" --> OSIGN
       CLI -- "oracle web composes the ReviewReader and hands it the page (ADR-040 inc 3)" --> OREVIEWS
       OWEB -- "Reviews: the read for /api/state and GET /api/review (ADR-040 inc 3)" --> OREVIEWS
       OREVIEWS -- "InertStore: sessions/ and pipelines/ under each project's state root, read only" --> STORE
       OREVIEWS -- "Manifest.locate: the state root and oracle.reviews.days" --> MANIFEST
       OREVIEWS -- "queue_path, read_queue: an overturn's follow-up, read only (ADR-043 inc 3)" --> CQUEUE
       OREVIEWS -- "LANDINGS_KEY: the landing records a ruling is read from (ADR-043 inc 3)" --> PIPELINE
       OREVIEWS -- "load: each rule's title, read only (ADR-043 inc 3)" --> CGUIDE
       OREVIEWS -- "all_rules, guidelines_in_store: the ids a ruleset is validated against, and its tree (ADR-043 inc 3)" --> RULES
       OWACT -- "an overturn's step: parse_key, derive, from a fresh read (ADR-040 inc 4)" --> OREVACT
       OREVACT -- "Reviews.verdicts, landing_id: the landing read again (ADR-040 inc 4)" --> OREVIEWS
       OREVACT -- "Derived, the step's shape" --> OCHAINVIEW
       OWEB -- "offers: the overturn keys of an opened landing (ADR-040 inc 4)" --> OREVACT
       OPANEL -- "offer: a detail's Open in Terminal key (ADR-042 inc 5)" --> OATTACH
       OWACT -- "an attach's step: parse_key, derive, job_row, from a fresh read (ADR-042 inc 5)" --> OATTACH
       OATTACH -- "row_key: the row the key names" --> OSCAN
       OATTACH -- "Derived, the step's shape" --> OCHAINVIEW
       CLI -. "injects the ReviewReader into RemoteActions (ADR-040 inc 4)" .-> OWACT
       CLI -- "guidelines verdicts overturn (ADR-040 inc 4)" --> OVERDOM
       CLI -. "injects BacklogFollowUp, a Facade over WORKITEM and QUEUED, and the privacy scan (ADR-040 inc 4)" .-> OVERDOM
       OVERDOM -- "get: the session's state, history and landing" --> SESSION
       OVERDOM -- "current, history, machine_for, record_verdicts: the user's fail" --> PIPELINE
       OVERDOM -- "overturnable, overturn_record, follow-up title, body and brief" --> CVERD
       CLI -- "session merge: record_landed, the landed commit (ADR-040 inc 3)" --> PIPELINE
       GDOM -- "the ruled entry's signed key (ADR-037 D4)" --> CGUIDE
       RULES -- "guidelines.user_rules_ruled: read_record, verify_record, each signed ruling the change adds (ADR-037 inc 2)" --> CSIGNING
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
       QUEUED -- "ModelLine: whether an entry's model needs the user's signature (ADR-037 D22)" --> CMODELLINE
       QUEUED -- "Confirmation, RECORD_PREFIX: an entry's signed plan (ADR-037 D23)" --> CSIGNING
       QUEUED -- "forbidden_entry: an entry's model on the forbidden list refused (ADR-037 D22)" --> RULES
       CQUEUE -- "SignedRecord, SigningRefused: signature_problem, an entry's record at the launch (ADR-037 D26)" --> CSIGNING
       CMODELLINE -- "forbidden_entry: ADR-030 D3's one match places a model on a rung" --> RULES
       RULES -- "guidelines.user_rules_ruled: LOG_NAME, RulingLog.records; config.rulings_by_user: LOG_NAME, the log refused (ADR-037 inc 2)" --> CSIGNSTORE
       RULES -- "guidelines.user_rules_ruled: load_user_config, signers_of, only when a signed ruling is new (ADR-037 inc 2)" --> CHOME

       SESSION --> FSM
       PIPELINE --> FSM
       WORKITEM --> FSM
       SESSION --> STORE
       PIPELINE --> STORE
       SESSION --> RULES
       PIPELINE -- "evaluate, grant_outcomes, the family gate records kept at the landing; design_snapshot at the advance that begins the build (ADR-032 inc 3, BUG_169)" --> RULES
       PIPELINE -- "run_builds: arming, build_record (ADR-041 inc 1)" --> CBUILDS
       RULES -- "build.passes: arming, build_answer (ADR-041 inc 1)" --> CBUILDS
       CBUILDS -- "set_by_configuration, command_key, declared_ecosystems" --> MANIFEST
       CLI -- "pipeline build, pipeline lint: run_builds, run_lints and the unarmed reason injected into the plug-in's handlers (ADR-041 D11)" --> CPIPEPLUG
       CLI -- "doctor's commands.build and commands.lint rows: arming (ADR-041 inc 1, 2)" --> CBUILDS
       PIPELINE -- "run_lints: lint_record (ADR-041 inc 2)" --> CLINTS
       PIPELINE -- "run_lints: arming (ADR-041 inc 2)" --> CBUILDS
       RULES -- "lint.clean: lint_answer (ADR-041 inc 2)" --> CLINTS
       RULES -- "lint.clean: arming, unarmed_reason (ADR-041 inc 2)" --> CBUILDS
       CLINTS -- "over_tree: a run over the tree in hand" --> CBUILDS
       MANIFEST -. "a scheduled build.passes: arming, at call time (ADR-041 inc 3)" .-> CBUILDS
       WORKITEM --> ITEMS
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
       CSWEEP --> GIT
       CSWEEP -- project_relative --> MANIFEST
       RULES -- "the last sweep and its age; owed_legs (ADR-041 inc 3)" --> CSWEEP
       CCTEL -- implements SampleSource --> STATS

       FSM --> METH
       RULES --> PROF
       RULES --> PRIVACY
       RULES --> MANIFEST
       RULES --> adapters
       RULES --> GIT
       RULES -- "lex, git_options: the commit route of privacy.clean" --> CSHELL
       RULES -- "session.no_machine_wide_kill: machine_wide (ADR-042 D13)" --> CKILLS
       CKILLS -- "commands: the simple commands of a script (ADR-042 D13)" --> CSHELL
       CLI -- "doctor and oracle status: probe an interpreter, check it against invariant's declared requirements (ADR-007 D20)" --> CPYDEPS
       SESSION -- "repository_env: worktree add, worktree remove, branch -d, the branch listing (BUG_174); resolve_commit: the store's HEAD a session starts at, started_at_sha (BUG_142)" --> GIT
       SESSION -- "manifest_tracking: isolate copies a local manifest (ADR-020 D11)" --> MANIFEST
       WORKITEM --> GIT
       MANIFEST --> GIT
       MANIFEST -- "load_user_config: the user level, 5a" --> CHOME
       OHOME -- "invariant_home: the one resolution of the home" --> CHOME
       CIDENT -- "set_local_config: writes invariant.id" --> GIT
       MANIFEST -- "locate: read_pointer, find_store, store_levels; an in-repo data store (ADR-035 D5): find_store by identity, store_levels, StoreAbsent" --> CSTORES
       MANIFEST -- "repo_identity" --> CIDENT
       CSTORES -- "the user level, repos:; the home's stores/" --> CHOME
       CSTORES -- "repo_identity, ensure the local ID" --> CIDENT
       CSTORES -- "init_repository: a new store" --> GIT
       CLI -- "store init, link, status; docs adopt's settings: write_repo_settings, write_store_settings; store clone: register_repos" --> CSTORES
       CLI -- "session start, resume, docs lock, store pull: pull, settings; store clone: clone_name, declared; store push and session merge's push after landing: push, with the store host's attribution trailers, settings_of" --> CSYNC
       CLI -- "store clone: clone, a WRITE; doctor's data store row (ADR-035 D5): changed_under, remotes; repository_env: the git session rebase, merge and push spawn (BUG_174)" --> GIT
       CSYNC -- "fetch, fast_forward, rebase, push (WRITES); ahead_behind, diff_names, diff_text, dirty_paths, merge_base" --> GIT
       CLI -- "store hook: scan_staged, scan_message, pre_push, relaxation, with the store host's attribution trailers (ADR-024 D5); install_hooks at store init, link, clone, push and session start; doctor's store privacy row: hooks_state, relaxation; doctor's data store row: hooks_state" --> CSCAN
       CSYNC -- "push: outgoing, scan_commits with the trailers handed in, relaxation" --> CSCAN
       CSYNC -- "AttributionTrailer, the type of what push is handed (ADR-024 D5)" --> PRIVACY
       RULES -- "privacy.clean: a store path's screen, screen_now, screen_staged, scan_staged, relaxation; a store commit's message, with the rule context's attribution trailers" --> CSCAN
       RULES -. "store_root_of: the store a path lies in, imported at call time" .-> CSTORES
       CSCAN -- "PrivacyScanner, scan_message with the trailers handed in, parse_allow; AttributionTrailer" --> PRIVACY
       CSCAN -- "commits_to_publish, commit_paths, commit_message, exists_at, blob_at, staged_files, staged_blob, remotes, common_dir, local_config_value; set_local_config (a WRITE)" --> GIT
       CSCAN -- "STORE_MANIFEST" --> CSTORES
       MANIFEST -. "check_store_key: privacy.store at load, imported at call time" .-> CSCAN
       CSYNC -- "read_store_manifest: what a clone declares" --> CSTORES
       CSYNC -- "normalise_origin: the url form of a clone's name" --> CIDENT
       MANIFEST -. "SYNC_DEFAULTS, validate: a store project's sync block, imported at call time" .-> CSYNC
       CCTEL --> GIT
       MANIFEST -- DEFAULT_PATTERNS, parse_allow --> PRIVACY
       PRIVACY -. project_relative, glob_matches, imported at call time .-> MANIFEST
       MANIFEST --> adapters
       PIPELINE --> adapters
       CC -- reads the sources --> AGENTS
       CC -- "parse, merge, AgentSource: plan_assets renders every agent with its overlay" --> CAGENTS
       CC -- "agents.library, agents.overlays, agents.tiers, host.tier_map, host.tier_effort, host.window_effort; project_relative" --> MANIFEST
       CC -- "the overlay's privacy scan; AttributionTrailer, which ATTRIBUTION_TRAILERS declares (ADR-024 D1)" --> PRIVACY
       CC -- "is_exempt_path: an overlay is policy (D10); agents_currency, AgentCopy, AGENTS_REPAIR: the library agents current and agent tier hints rows" --> RULES
       CLI -- "AgentSource, for agents show and its section list" --> CAGENTS
       CAGENTS -- the neutral format it parses --> AGENTS
       MANIFEST -- "TIERS: the vocabulary agents.tiers, host.tier_map and host.tier_effort are checked against" --> CAGENTS
       AGENTS -. names commands, each parsed by a test .-> CLI
       DOCSD -- "plan_starter: the docs starter's templates (ADR-018 D11)" --> SCAFFOLD
       CREPLAY -- drives in-process --> CLI
       CREPLAY --> CONF
       CREPLAY -- "REPOSITORY_ENV: a replay's git finds the scenario's repository by its directory (BUG_174)" --> GIT
       CONF -- get_rule --> RULES
       CONF -- PREDICATES and the standing names --> CVERD
       CONF --> CONFDATA
       RULES -- load, the render plan, the ruleset and drift gates, parse_baseline, definition_of; phases_for, select, and the TurnIndex, EditAdvisory and EditGuidelines it answers; ruleset_location, for the paths its fixes offer --> CGUIDE
       CC -- render_turn_index, render_edit: the pure renderers it only wraps --> CGUIDE
       CGUIDE -- project_relative, glob_matches --> MANIFEST
       RULES -- evaluate, with the bytes, masks, references, the change's history and the fitness runs as callables; ratchet, growth; na_answer, for the verdict plan; fitness_answer over test_runs (ADR-032 inc 5) --> CFIND
       CFIND -- Guideline and NaCondition, the ruleset model it evaluates; BaselineEntry; matches, meets, path_exception --> CGUIDE
       CFIND -- project_relative --> MANIFEST
       CLI --> GDOM
       CLI -. injects INSTRUCTION_FILES and agent_copies into the rule context, PIPELINE and OGATES from .-> CC
       CLI -. "injects ATTRIBUTION_TRAILERS into the rule context (ADR-024 D1), and into the store's screen for the host its own level names (D5), from" .-> CC
       GDOM -- render_checklist, split_managed, for show; ROLE_PHASES, phases_for, select, render_selected, for show --phase --> CGUIDE
       GDOM -- plan_render, plan_baseline, ruleset_or_refuse, touched_paths, policy_relpath --> RULES
       CLI -. "hands SessionDomain.docs_write in as GDOM's admit (ADR-014 D5, inc 4c-2)" .-> GDOM
       GDOM -- plan_verdicts, read_standings --> RULES
       GDOM -- record_verdicts --> PIPELINE
       GDOM -- "add_exception, lower_severity, replace_default, fill_defaults, default_standings: except, loosen and adopt (ADR-032 inc 2)" --> CGUIDE
       DOCSD -- "fresh_defaults: the starter's ruleset and catalogue, the adopt writer's (ADR-032 D1, inc 2)" --> GDOM
       RULES -- "guidelines.user_rules_ruled: unruled_changes against the base's copy (ADR-032 inc 2); rulings_in, plan_holds_ruling (ADR-037 inc 2)" --> CGUIDE
       RULES -- plan_verdicts asks parse_submission and check_all, read_standings asks standings and unowed, every read handed in as Facts; overturn_in_force, for an override's refusal and its grants (BUG_203) --> CVERD
       CVERD -- NaAnswer --> CFIND
       CVERD -- Guideline, Ruleset, digest_of, meets --> CGUIDE
       CVERD -- project_relative --> MANIFEST
       CLI -- "docs assess, docs adopt, doctor's docs adoption row" --> DOCSD
       CLI -- "docs venv, docs build; doctor's docs mandate, docs venv and plantuml rows" --> DOCSD
       DOCSD -- "srcdir_of, docs_store_root, tree_digest, BuildRecord, read_record: the record it writes" --> CNEEDS
       DOCSD -- "diagnostics: one reading of a Sphinx run; conf_facts: a conf.py's extensions and needs_types directives" --> SPHINX
       RULES -- "docs.builds_strict, docs.needs_traceable: srcdir_of, tree_digest, read_record, load_needs_json, check, by_setting, sample, advise" --> CNEEDS
       CLI -- "init: srcdir_of, resolve_srcdir: the docs project the adapters skip" --> CNEEDS
       PIPELINE -- "srcdir_of: the docs project a run's adapter skips" --> CNEEDS
       PIPELINE -- "tree_signature: the tree a coverage run measured, the gate receipt (ADR-026); the tree every test run ran over (ADR-032 inc 5)" --> GIT
       SWEEPD -- "srcdir_of: the docs project the sweep's adapter skips" --> CNEEDS
       MANIFEST -. "type_problems, link_rule_problems, resolve_srcdir: the docs.needs load check, imported at call time" .-> CNEEDS
       CNEEDS -. "project_relative, DEFAULTS, imported at call time" .-> MANIFEST
       RULES -. "docs.assessment, docs.area_documented, imported at call time" .-> DOCSD
       DOCSD -- "headings, links: the reader for docs.format; detect_format; rst_directives, the element needs" --> CDOCFMT
       DOCSD -- "render_rule_needs, render_checklist: the starter's two generated pages; ruleset_location: where the starter's ruleset goes" --> CGUIDE
       CLI -- "init: plan_starter, write_starter, sync_venv, adoption_note" --> DOCSD
       CLI -- "docs decision new: new_decision" --> DOCSD
       CLI -- "docs migrate adr, prose: migrate_adr, migrate_prose" --> DOCSD
       DOCSD -- "convert_adr, convert_prose: pandoc's tree rewritten, pandoc handed in" --> CMDCONV
       WORKITEM -- "item migrate: srcdir_of, ITEMS_PAGE" --> CNEEDS
       WORKITEM -- "item migrate's bodies: item_body_converter, unconverted_in (ruling 20)" --> DOCSD
       RULES -- "docs.design_home, items.decisions_linked, docs.decisions_recorded: prefixes_of, cited_ids, latest_record" --> CNEEDS
       RULES -- "design_snapshot, docs.ahead_of_code: types_of, directives_of, the decision role's directives (ADR-032 inc 3)" --> CNEEDS
       RULES -- "design_snapshot: rst_directives, whether a page holds a decision need (ADR-032 inc 3)" --> CDOCFMT
       RULES -- "docs.increments_carried: rst_increments, an accepted record's Increments rows (ADR-031 inc 7)" --> CDOCFMT
       RULES -. "docs_folder: the guidelines gates' fixes name the docs project's guidelines folder, imported at call time" .-> CNEEDS
       SESSION -- "decisions_add: types_of, prefixes_of" --> CNEEDS
       SESSION -- "docs_lock, docs_unlock, docs_take_over, release_docs_lock: DocsLock, resolve_unit; docs_access, docs_read_lease, docs_heartbeat, docs_notice: read_config, classify, then grant_free, touch (inc 4b)" --> CDOCLOCK
       RULES -- "store.docs_lock_held: read_config, classify; DocsLock.standing on a governed path only (ADR-014 D5, inc 4b); the store leg: read_config, in_unit; store.docs_lock_released: DocsLock.outcome (D9, inc 4c-1); data_paths, a store path never exempt but under a data record (inc 4c-2)" --> CDOCLOCK
       OSCAN -- "docs_lock_views: the lease record read for each session row (inc 4b)" --> CDOCLOCK
       CLI -- "for_payload: store_root_of, a path in another project's store (inc 4b)" --> CSTORES
       CLI -. "injects lease_host_alive, the oracle's reading of the attention sidecar" .-> SESSION
       CDOCLOCK -- "JsonStore.locked: the lease record in the store's git dir" --> STORE
       CDOCLOCK -- "common_dir (only when the disk read cannot answer), resolve_commit, diff_names, dirty_paths" --> GIT
       CDOCLOCK -- "common_dir_of: the store's git dir read from disk, no subprocess (inc 4b)" --> CIDENT
       CSTORES -- "parse_docs_lock: store.docs_lock refused at load" --> CDOCLOCK
       CDOCLOCK -. "glob_matches, RECORD_PATH_KEYS, imported at call time" .-> MANIFEST
       WORKITEM -- "items.decisions_linked before an item write" --> RULES
       CGUIDE -- "id_stem, is_need_id: rule need ids and decided_by" --> CNEEDS
       DOCSD -- "docs.assess, docs.adopt, ADOPT_MODES, path_for, project_relative, glob_matches" --> MANIFEST
       DOCSD -- source_areas --> adapters
       CLI -- "init: detect, init_settings, each told docs_srcdir; doctor's coverage row" --> adapters
       DOCSD -- tracked_files --> GIT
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
       CMIGRATE -- "plan_to_store, write_store, transfer, commit_store, remove_from_repo; plan_to_repo, lay_repo_leg, commit_repo_leg, remove_from_store (inc 7b); read_marker, write_marker, carry_queue (ADR-035 inc 4)" --> CSTOREMIG
       CMIGRATE -- "LOCK, queue_path: the carry holds locks/queue.lock (ADR-035 inc 4)" --> CQUEUE
       CMIGRATE -- "link_repo: the user level's link, at once; unlink_repo after a move back lands (inc 7b)" --> CSTORES
       CMIGRATE -- "start parked, isolate, record_migrate, docs_write, record_store_landed, finish_migrate" --> SESSION
       CMIGRATE -- "start the chore pipeline" --> PIPELINE
       CMIGRATE -- "committed_wiring, remove_committed; after the merge, install_hooks and install_assets as local; local_wiring, commit_local, and after the merge retire_local (inc 7b)" --> CC
       CMIGRATE -- "HOMES, conf_excludes: a content folder, a conf.py reading the docs project (ADR-020 D8)" --> SPHINX
       CSTOREMIG -- "fast_export, fast_import, fast_forward, delete_ref, commit_only (force for the wiring), init_repository, reset_soft, restore_paths (WRITES); files_under, changed_under, exists_at, is_ignored, is_ancestor, current_branch" --> GIT
       CSTOREMIG -- "plan_store_path, lists, read_store_manifest, repo_name, StoreLink, holds_comments; commit_paths: the carry's commit (ADR-035 inc 4)" --> CSTORES
       CSTOREMIG -. "parse, queue_digest, PLAN_PAGE: the carry's check, imported at call time (ADR-035 inc 4)" .-> CQUEUE
       CSTOREMIG -- "standing: fetch and compare, moving nothing; settings" --> CSYNC
       CSTOREMIG -- "the lease record, read for a held unit" --> CDOCLOCK
       CSTOREMIG -- "repo_identity, new_local_id, write_local_id" --> CIDENT
       CSTOREMIG -- "load_user_config: the link already written" --> CHOME
       CSTOREMIG -. "RECORD_PATH_KEYS, manifest_tracking, from_raw, _overlaid; srcdir_of, imported at call time" .-> MANIFEST
       MANIFEST -. "marker_note: a store that does not list the repo mid-move, imported at call time" .-> CSTOREMIG
       SESSION -- "write_marker, clear_marker" --> CSTOREMIG
       CLI -- "init's configuration report: catalogue, core_report, render_report; the home: HOMES, home_question, home_of (ADR-020 D4)" --> CQUEST
       CLI -- "init's questionnaire: Draft, plan, route; command_problems for doctor" --> CQUEST
       CLI -- "interactive init: the level, the core sections, the user level's writes" --> CCONFIG
       CLI -- "_questionnaire_prompter: a terminal, or nobody" --> CPROMPTS
       CCONFIG -- "say, choose, ask" --> CPROMPTS
       CCONFIG -- "resolve_entry, parse_answer, check, route, Draft; placed: the review's rows (ADR-017 D3.3)" --> CQUEST
       MANIFEST -. "validate: overridden, the questionnaire block at load (ADR-017 D11), imported at call time" .-> CQUEST
       CCONFIG -- "write_user_defaults" --> CHOME
       CHOME -. "StoreWrite, holds_comments: at call time" .-> CSTORES
       CQUEST --> QCAT
       CQUEST -- "levels, get, source_of, profile_names, DEFAULTS, RECORD_LOCATIONS" --> MANIFEST
       CQUEST -- "PROJECT_SPECIFIC: what the user level refuses" --> CHOME
       CQUEST -- "POINTER_KEYS: what a pointer holds; without: a key removed" --> CSTORES
       CQUEST -- "PATTERNS: privacy_patterns choices" --> PRIVACY
       CQUEST -- "available: ecosystems choices" --> adapters
       MANIFEST -. "validate, rule_level: the steps section, imported at call time" .-> CSTEPS
       CSTEPS -- "tree_signature, main_checkout, toplevel" --> GIT
       RULES -- "step.&lt;name&gt;: declared, runs, matching_run, tree_of" --> CSTEPS
       STEPSD -- "declared, due, the record's shape" --> CSTEPS
       STEPSD -- "run_command: the step's timeout and environment" --> PIPELINE
       STEPSD --> STORE
       STEPSD -- tree_signature --> GIT
       SESSION -- "run_due: session.before_merge, session.before_teardown; run_after_merge" --> STEPSD
       PIPELINE -. "run_due: pipeline.enter.&lt;state&gt;, imported at call time" .-> STEPSD
       CLI -- "step run, step list; session.before_handoff" --> STEPSD
       CLI -- "rules_for, open_debts, debts_line" --> CSTEPS
       OSCAN -- "open_debts, debt_summary" --> CSTEPS
       MANIFEST -. "validate: judge, imported at call time" .-> CRULINGS
       CRULINGS -- "Level, _load_profile, profile_names, location, configured" --> MANIFEST
       CRULINGS -- "user_config_path" --> CHOME
       CRULINGS -- "STORE_MANIFEST, _write_atomic" --> CSTORES
       RULES -- "config.rulings_by_user: is_config_file, changed_rulings; changed_ruled over the ruleset and catalogue (ADR-032 inc 2); is_user_config, changed_signing (ADR-037 inc 2)" --> CRULINGS
       CLI -- "rules loosen, rules carry-over, rules list, doctor's rulings row" --> CRULINGS

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 1,
:need:`DEC_ADR_021_I1`).** A project's own steps. ``core/steps`` is the
read side: what ``steps`` declares and the load's refusals, which state a
point guards, which tree a step judges, and the record of runs and debts
under the state root (``steps.json``). ``MANIFEST -. CSTEPS`` is
``validate`` and ``rule_level`` asking it at call time, so a ``step.<name>``
id is known once declared. ``RULES --> CSTEPS`` is each step's rule,
``step_spec``, built from the manifest at each lookup and never added to
the registry. ``domains/steps`` runs a step through ``run_command``, which
gains a timeout and an environment for it (``STEPSD --> PIPELINE``), and
writes the record. The lifecycle commands run the steps due at their point
before their gates read them: ``SESSION --> STEPSD`` for a merge, a
transition into ``merged`` and a teardown, ``PIPELINE -. STEPSD`` for an
advance (imported at call time, since ``domains/steps`` imports the
pipeline's seam), and ``CLI --> STEPSD`` for ``step run``, ``step list`` and
``session.before_handoff``. ``OSCAN --> CSTEPS`` is the oracle reading the
open debts. Increment 2 (:need:`DEC_ADR_021_I2`) moves no arrow:
``SESSION --> STEPSD`` gains ``run_after_merge``, which ``session merge``
calls once the session is ``merged``, and ``RULES --> CSTEPS`` gains
``holding_run``, the run that decides an after-merge step's hold, and
(BUG_144, :need:`DEC_ADR_021_B144`) ``session_anchor``, the merged commit
read from the record when the session branch is gone. ``core/machines`` attaches a step's rule as an entry gate of the
state its point names, by state id (``core/fsm``'s ``inject_entry``), and
reads ``core/steps`` to know which.

**Built (ADR-021 increment 3, :need:`DEC_ADR_021_I3`).** Rulings.
``core/rulings`` is the one answer to what a configuration loosens (D6): a
registered rule below its ``standard`` level, a profile that sets one there
(keyed ``profile``) and an ``extra_machines`` entry shadowing a shipped
machine (keyed ``machine.<name>``), judged on the levels as configured,
before the environment's escapes. ``MANIFEST -. CRULINGS`` is ``validate``
asking it at every load, at call time, since ``core/rulings`` imports the
manifest's ``Level`` and profiles (``CRULINGS --> MANIFEST``).
``CLI --> CRULINGS`` is ``rules loosen`` and ``rules carry-over`` (D7, D8),
which plan the entries, ask at a terminal, and write them in place in the
project's own level through it, and the surfaces that show an unruled
loosening: ``rules list`` and ``doctor``'s ``rulings`` row.
A shadowing machine is read through ``core/machines.shipped_ids`` at call
time; ``core/machines`` is not drawn here. ``RULES --> CRULINGS`` is
``config.rulings_by_user``, the ``pre-tool-use``
rule that refuses an agent's edit adding or changing a ruling. The host
evaluates it as it evaluates every ``pre-tool-use`` rule, so no arrow
leaves ``hosts/`` for it. ADR-032 increment 2 (:need:`DEC_ADR_032_I2`)
widens its reach to the configured guidelines ruleset and its catalogue:
the same arrow gains ``changed_ruled``, every ``ruled`` mapping an edit
adds or changes, and the host is unchanged.

``MANIFEST --> CHOME`` is the user level of the configuration (ADR-014 D3,
increment 2): ``core/home`` reads ``~/.invariant/config.yaml``, and the manifest
merges its ``defaults`` below the project's own settings. ``OHOME --> CHOME``
keeps one resolution of the home directory: the oracle's ``oracle_home`` asks
``core/home``, because nothing in ``core/`` may import the oracle and the
manifest now needs the home too. ``core/identity`` (D4) is a repository's
identity, read from the git common directory's config without a subprocess;
its one write, ``invariant.id``, goes through ``core/git``. ``MANIFEST --> CSTORES`` is ``Manifest.locate`` (D2): at a git top level with no in-repo
manifest it asks ``core/stores`` for the repo's pointer and its store, and
for the store's levels, refused unless the store lists the repo. ``CLI --> CSTORES`` is ``invariant store init``, ``link`` and ``status``, and
``store clone``'s registration (``register_repos``, ADR-014 D7, increment 5a);
the write a link makes, the user level's ``repos:``, lives in
``core/stores`` beside the reads it must agree with (the linked-identity
index it once wrote for a user-level shim is gone with that shim, ADR-020 D9).
Since ADR-035 increment 2 (:need:`DEC_ADR_035_I2`) ``CLI --> CSTORES`` is
also ``commit_paths``, which the CLI wraps as the record committer it
injects into ``domains/queue`` for a queue in an in-repo project's data
store; ``CSTORES --> GIT`` gains the commit it makes there, by pathspec,
through ``core/git.commit_only``.
``CLI --> CSYNC`` is a store's sync (ADR-014 D7, increment 5a): session start,
resume and ``docs lock`` pull the store first, and ``store pull`` and ``store
clone`` are its commands. The release that lands a store's docs, ``docs
unlock`` and ``session merge``, pulls over the same arrow with the replay
(D6, increment 5b). ``core/storesync`` reaches a remote only through
``core/git``'s named writes, and the CLI, never a hook, calls it: a hook must
never wait on the network. ``core/storescan`` is the store's privacy screen
(ADR-014 D8, increment 6, :need:`DEC_ADR_014_I6`): the store's own
``privacy`` block read at a commit, the index or the working tree, the
commits a push publishes and their scan, the ``privacy.store.scan``
relaxation, and the git hooks it installs through the store's local
``core.hooksPath``. ``CSYNC --> CSCAN`` is the push (``store push``, and
push after landing from ``session merge``), which publishes only once every
outgoing commit passed; ``CLI --> CSCAN`` is ``store hook``, which those
hooks run, the install at ``store init``, ``link``, ``clone``, ``push`` and
``session start``, and ``doctor``'s ``store privacy`` row and its ``data
store`` row's hooks (:need:`DEC_ADR_035_D5`). ``RULES -->
CSCAN`` is ``privacy.clean`` spelling a store path against the store at the
edit, at a commit made in the store and at the review boundary, so the
existing gate covers a store edit in the turn it happens; ``RULES -.
CSTORES`` is ``store_root_of``, which names the store a path lies in.
``MANIFEST -. CSCAN`` refuses a ``privacy.store`` block at load. The screen
itself reaches no network: the hooks may call it. The oracle's existence
checks ask ``Manifest.is_project_root`` (D10), over the arrows from ``OINDEX``,
``OSCAN`` and ``OGATES`` to ``MANIFEST`` that already exist.

``CC --> PLAN`` and ``CC --> RULES`` are the host adapter reading ``core/`` directly,
which the dependency rule below permits — arrows point down — and which the
diagram had recorded for neither. ``CC --> CGUIDE`` is the third such arrow
(ADR-012's A5 ruling D8): the turn index and everything an edit carries are
written by pure renderers in ``core/guidelines``, and the host only indents or
wraps their lines, so a second host writes the same text. ``RULES`` was the older of the two and went
undrawn: ``build_context`` has asked ``standdown_in_force`` whether enforcement is
held since the stand-down shipped. ``PLAN`` is new, and it is the arrow that
keeps the turn projection honest. The host prints how far along a session's
plan is, and so do ``session resume`` and ``session plan show``; three
hand-assembled renderings of one list is three chances for a printed total to
disagree with the numbers the commands take, so the arithmetic lives once in
``core/plan`` and the callers sit above it. The two readers there are separate on
purpose — ``render_lines`` answers a question somebody asked and lists every
entry, ``summary_lines`` is injected into every turn and is capped at two lines —
but they count from the same ``progress()``, which is what makes them unable to
disagree.

``CC --> CAGENTS`` is the fourth arrow of that kind (ADR-012 D8, A6
increment 2). A library agent is shipped as a host-neutral source.
``CAGENTS --> AGENTS`` is the format ``core/agents`` parses; the host reads the
file and hands it the text. ``hosts/claude_code.render_agent`` turns the parsed
``AgentSource`` into this host's agent file: capabilities become a ``tools:``
line, the section anchors are dropped, and no model line is written.
``plan_assets`` renders every agent through it, so the classifier judges an
installed copy against the render. ``CLI --> CAGENTS`` is ``agents show``, which
prints the render or, with ``--sections``, the source's anchor ids.
``core/agents`` imports no host, which ``tests/test_agents.py`` scans for.

A6 increment 3 adds the overlay. ``core/agents.merge`` applies a project's
overlay, whose text the host reads and hands in, to the parsed source, so
the merge stays pure. The host now takes the manifest: ``CC --> MANIFEST`` is
``agents.library``, the list an install covers, ``agents.overlays``, and
``project_relative``, which refuses an overlay path outside the project.
``CC --> RULES`` gains ``is_exempt_path``, the isolation rule's own question,
because an overlay is policy and may not be exempt (ADR-012 D10).
``CC --> PRIVACY`` is the scan of the merged text, which refuses only what
the overlay brings.

``CC --> CSHELL`` and ``RULES --> CSHELL`` are one shell reader with two
callers (ADR-025 D2, BUG_125). ``core/shell`` is the lexer BUG_132 built for
the commit route of ``privacy.clean``, lifted out of ``core/rules`` with the
reading of git's own options, and ``working_directories``, the directories a
command's commands run in. The host reads that to place a subagent's shell
call for an actor row (ADR-025 D1; ``state_model.rst``, "Attribution"), and
the rule reads the same lexer for which ``git commit`` a command runs and
where, so the two cannot disagree about how bash splits a line.
``core/shell`` imports nothing of the library.

``RULES --> CKILLS --> CSHELL`` is ``session.no_machine_wide_kill``
(:need:`DEC_ADR_042_D13`, BUG_202), the ``pre-tool-use`` rule that refuses a
kill picking its processes by name or command line. ``core/kills`` knows what
``pkill``, ``killall``, ``kill`` and the listings before them mean, and asks
``core/shell.commands`` for the simple commands of the text, on the lexer the
two callers above share. It is pure: nothing is run, listed or signalled. The
host evaluates the rule as it evaluates every ``pre-tool-use`` rule, so no
arrow leaves ``hosts/`` for it.

``CLI --> CPYDEPS`` is the one reader of whether a Python environment holds
what the installed invariant declares (:need:`DEC_ADR_007_D20`). The CLI runs
the probe, in process for its own interpreter and as ``<python> -I -c`` for an
agent's, through the ``_python_probe`` seam the suite replaces, and hands the
answer to ``core/pydeps.check``. ``doctor``'s interpreter rows, its ``python
dependencies`` row and ``oracle status``'s ``interpreter`` and ``web python``
lines all print that one check. ``core/pydeps`` imports nothing of the
library and runs nothing itself.

``CC --> PRIVACY`` carries a second name since BUG_127, ``AttributionTrailer``
(ADR-024 D1). Claude Code asks an agent to end each commit with a
``Claude-Session`` trailer linking the host session, and ``links`` read it as a
leak on every commit. Which trailer a host writes is the host's answer, so
``hosts/claude_code`` declares it (``ATTRIBUTION_TRAILERS``: the token and the
whole shape of its value), and ``core/privacy`` reads a commit message's
trailer block without knowing any host's token (``scan_message``). Nothing
below the CLI imports a host, so the CLI supplies the declarations as
``RuleContext.host_attribution_trailers`` on the rule context it builds, the one
the commit hook and ``invariant check`` evaluate (``CLI -. injects
ATTRIBUTION_TRAILERS into the rule context .-> CC``). ``PipelineDomain`` and the
oracle's gate cache are not handed them: a transition gives ``privacy.clean`` no
commit message. A ``host.kind`` with no adapter declares none, and then every
line of a message is read alike. Since BUG_133 (ADR-024 D5) a store commit's
message is read the same way: ``privacy.clean``'s store route hands the rule
context's declarations to ``StoreScreen.scan_message``, and the store's own
screen, which a git hook runs with no project, is handed by the CLI the
declarations of the host the store's own level names
(``store_attribution_trailers``): the ``commit-msg`` and ``pre-push`` hooks
directly, the push through ``storesync.push``.

A6 increment 4 adds the drift rule, ``agents.rendered_current`` (ADR-012 D8,
the A6 ruling 10). Its answer has to be the install plan, so "current" means
what ``agents install --dry-run`` says, and the plan is the host's. So the
host answers it as ``ClaudeCodeHost.agent_copies``, one ``AgentCopy`` per agent
read off ``plan_assets``, and the CLI hands that method down as
``RuleContext.host_agent_plan``, beside the instruction files: on every rule
context, to ``PipelineDomain`` and to the oracle's gate cache (``CLI -. injects INSTRUCTION_FILES and agent_copies ... .-> CC``). A ``host.kind`` with no
adapter gets ``None``, the rule is N/A, and ``core/machines`` leaves it off the
landing. The judgement is ``core.rules.agents_currency``, and the host's own
``library agents current`` row asks it of the same plan (``CC --> RULES``), so
``doctor`` and the landing gate cannot disagree. ``uninstall --remove-assets``
no longer refuses on an agent whose render is refused: its plan judges that
copy against the render without the overlay, and keeps one it cannot judge.

A6 increment 5 moves the agent bodies onto the engine (ADR-012 D8, the A6
rulings 9 and 14). ``AGENTS -. names commands .-> CLI`` is how a body
reaches the engine. It is dotted because a body is text an agent follows,
not code that imports. ``feature-architect`` reads ``invariant guidelines show --phase design --touched`` before it plans, and
``compliance-reviewer`` runs ``guidelines show --phase review --touched``, ``check guidelines.mechanical_clean``, ``guidelines verdicts show`` and one ``guidelines verdict`` per owed rule, then pastes the standings into its report. On the
line ``guidelines show`` prints with no ruleset, both fall back to the checklist
under ``paths.docs``. The commands are literal text, so the render never reads
a ruleset. ``tests/test_agent_bodies.py`` parses every command a shipped body
names with the CLI's own parser, so a renamed flag fails a test rather than
leaving an instruction nobody can run. No gate asks whether the design agent
read its rules (ruling 14).

A7 increment 1 adds the capability tiers' vocabulary (ADR-012 D9, the A7 rulings
1, 4 and 14). ``core/agents`` owns ``TIERS``, three names with no order, so "at least
deep" cannot be said. A source may state one as its default. ``MANIFEST -- TIERS --> CAGENTS`` is how ``agents.tiers`` and the keys of ``host.tier_map`` are
checked against that one list. ``core/agents`` imports nothing back and stays free
of anything doing I/O. A ``tier_map`` value is one line of text the engine never
interprets.

A7 increment 2 renders the hint (ADR-012 D9, the A7 rulings 1 to 6). ``CC --> MANIFEST`` gains ``agents.tiers`` and ``host.tier_map``, and no other arrow moves.
``ClaudeCodeHost.tier_hint`` resolves an agent to its tier (``agents.tiers``, then the
source's, then none) and that to the map's value, and ``render_agent`` writes the
value as one ``model`` line after ``tools:``. So the render is no longer model-free
when a project has a map, and with an empty one it is byte for byte what it was.
A copy differing from the render only in that line is ``tier hint moved``, a
state of ``assets.classify`` for the agent kind. The host reports such a copy as
current on its ``AgentCopy``, so ``agents_currency`` and everything behind it never
see the state, and no gate can read a hint. ``doctor``'s ``agent tier hints`` row is
the host's own and is outside every gate.

ADR-039 increment 1 adds a second rendered hint (:need:`DEC_ADR_039_D4`,
:need:`DEC_ADR_039_I1`). ``CC --> MANIFEST`` gains ``host.tier_effort`` and
``host.window_effort``, ``MANIFEST --> CAGENTS`` checks ``tier_effort``'s keys
against ``TIERS``, and no arrow is added. A tiered agent's ``TierHint`` also
carries its effort level, ``host.tier_effort``'s entry else the host
adapter's, and ``render_agent`` writes it as one ``effort`` line after the
``model`` line. A tiered agent's render therefore always carries a level;
``assets.classify`` reads the ``model`` and ``effort`` lines alike as the
hint, so a copy installed before them reads ``tier hint moved``. The levels
themselves (``EFFORT_LEVELS``) are the host's, never the engine's.

A7 increment 3 adds the audit record (ADR-012 rulings 9 to 11), and one arrow:
``CC --> CCTEL``, labelled for the one name it carries. ``claude_code`` asks
``subagent_model`` for the model a subagent run's own transcript shows, the first
time that run acts in a pipeline and at a verdict stamp. The two modules stay
apart for the reason given below, where ``claude_code_telemetry`` is described: the
hook owns when to ask and what the answer is for, and the reader owns the
undocumented format. Both are one host's modules, so no layer boundary is crossed
and nothing needs injecting, as with ``CC -. reads the claim token named by .-> CCLAUNCH``. It adds no import weight to the hook path, since ``claude_code`` already
reached the reader through ``claude_code_launch``. ``core/rules.RuleContext`` removes
``evidence.audit`` when it is built, so no rule can see the record, whoever builds
the context.

``DOCSD`` is ``domains/docs``, the assessment of the architecture docs (ADR-016
D1 to D3, increment 1). It is not an FSM, like ``stats``: ``assess`` reads the
docs at the resolved ``paths.docs`` and returns their gaps by check
(``sections``, ``areas``, ``links``) with a digest of every input, and writes
nothing; only adoption writes (below). ``DOCSD --> CDOCFMT`` is how it reads a doc: ``core/docformat`` holds
one reader per ``docs.format`` (markdown, and rST as ``sphinx``, built in ADR-018
increment 2), pure, answering headings and links with their lines; a format
with no reader is "not assessable", never a pass. An rST link that names a
Sphinx document without its suffix (a ``:doc:`` target, a ``toctree`` entry)
resolves to the file with any suffix the reader reads. ``DOCSD --> adapters`` is the ``source_areas`` hook
(D2), which takes the tracked files as a parameter because an adapter asks
git nothing, so ``DOCSD --> GIT`` is ``tracked_files``. ``CLI --> DOCSD`` is
``invariant docs assess``, and ``invariant docs adopt`` (D7, D8, increment
4), the one route by which the domain writes: ``plan_adoption`` decides what
an adoption in place or by copy would do and refuses what it must,
``copy_adoption`` copies into the docs location and writes the receipt
``.invariant-adoption.yaml`` there (never the original), and
``adoption_drift`` names each original file moved since, for ``docs assess``
and ``doctor``'s ``docs adoption`` row alike. The settings it decides are
written by the CLI at the project's own level, through ``core/stores``
(``CLI --> CSTORES``): ``write_repo_settings`` for the in-repo manifest,
``write_store_settings`` for this repository's block in its store; both
refuse to rewrite a file holding comments. ``doctor``'s ``docs assessment`` row asks the rule
``docs.assessment`` directly, and the rule asks the domain: ``RULES -.-> DOCSD`` points up, against the dependency rule below, and is drawn dotted
because the import is made at call time inside the rule, exactly as the
memory rules have long imported ``domains/memorystore``. ADR-016 draws this
arrow (``RULES --> DOCS``). No machine names that rule. The one pipeline
route into the domain is ``docs.area_documented`` (ADR-016 D6, increment 3),
injected at the landing only under ``docs.onboarding: incremental``: it asks
the domain for the assessment of the session's tree and for the area each
touched source file lies in, through the same dotted arrow.

The docs project (ADR-018 increment 3) adds ``CNEEDS``, ``core/needs``. ``CLI --> DOCSD`` gains ``invariant docs venv [--check]``, which creates or re-syncs
``<srcdir>/.venv`` with ``uv`` from the pinned ``requirements.txt`` and records the
file's hash in the environment, and ``invariant docs build``, which runs that
environment's own ``sphinx-build -E -W --keep-going -n -b html -D needs_build_json=1 <srcdir> <state>/docs/build/html`` and writes the record
(``DOCSD --> CNEEDS``) under the state root for the source tree's digest, with
the run read by the ``sphinx`` adapter's ``diagnostics`` (``DOCSD --> SPHINX``), the
one reading of a Sphinx run. ``RULES --> CNEEDS`` is the two landing gates,
``docs.builds_strict`` and ``docs.needs_traceable``: they compute the digest of
the session's tree, or of the store's main checkout for a docs project kept
in a store (``docs_store_root``, BUG_123), read the record from the project's
state root and, when green, its ``needs.json``, and
run nothing, so ``pipeline gates`` and the oracle's gate cache can ask them.
The docs starter (ADR-018 D11, increment 4) is the domain's third write.
``CLI --> DOCSD`` gains ``init``'s ``plan_starter``, ``write_starter`` and
``sync_venv``: ``plan_starter`` reads the configuration being written for its
need types, its assessment sections and the source areas (``DOCSD --> adapters``), fills the templates (``DOCSD --> SCAFFOLD``), renders the three
generated guidelines pages (the checklist, the rules and the pattern
catalogue) from the starter's ruleset through ``core/guidelines``' pure
renderers (``DOCSD --> CGUIDE``), and refuses, writing nothing, where the
source directory would be the root, already holds a ``conf.py``, or holds a file
the starter would write. The starter's ruleset is ADR-032's default set
(increment 1a): the four layers with empty ``paths``, the five ``solid.*``
rules, ``patterns.named-or-declined``, ``docs.design-before-code`` and the
mandate's two rules, each stamped with its ``origin`` (``origin_digest``), and
the catalogue copied beside it. Since ADR-032 increment 2 the starter takes
both from ``domains/guidelines``' ``fresh_defaults``, the writer ``guidelines
adopt`` uses for a project with no ruleset (``DOCSD --> GDOM``), so ``init``
and ``adopt`` write one text; ``domains/guidelines`` imports no other domain,
so the arrow makes no cycle. The rules' ``applies_to`` is the configured
ecosystems' adapters' ``source_globs`` (``**`` where none answers), and the
plugins block's kit ``tests`` part their ``test_globs`` (``default_test_globs``,
empty where none answers; :need:`DEC_ADR_033_I1`).
The assessment's ``areas`` check reads, in a
sphinx-needs project, only the title and content of each ``element`` need,
found by ``core/docformat``'s ``rst_directives``.
The default of ``docs.needs.srcdir``, the increment-2 rule, is
``core/needs.default_srcdir``. It lived in the ``sphinx`` adapter while the
adapter's detection read it against the default ``paths.docs``; since ADR-020
D8 (increment 1) detection skips the source directory the engine resolved
instead, handed to every adapter as ``docs_srcdir`` when it is made
(``adapters.get_adapter``, ``adapters.detect``), so the rule lives with the
key it defaults and the ``CNEEDS --> SPHINX`` arrow is gone. An adapter still
imports nothing from the engine: ``init`` (``CLI --> CNEEDS``), a pipeline's
test run (``PIPELINE --> CNEEDS``) and the sweep (``SWEEPD --> CNEEDS``) resolve
the directory with ``srcdir_of`` and hand it down, and an adapter told nothing
skips nothing, never a fixed ``docs/``. ``MANIFEST -.-> CNEEDS`` is dotted for the reason
``RULES -.-> DOCSD`` is: ``core/manifest`` asks ``core/needs`` to check the
``docs.needs`` block at load, through an import made at call time, because
``core/needs`` reads ``project_relative`` back from the manifest
(``CNEEDS -.-> MANIFEST``, also made at call time). Neither module imports the
other at import time, so the pair is no import cycle.

The migration (ADR-018 D14, increment 6) adds ``CMDCONV``, ``core/mdconvert``.
``CLI --> DOCSD`` gains ``docs migrate adr`` and ``docs migrate prose``, and
``DOCSD --> CMDCONV`` is the conversion: the domain finds the pandoc that
``pypandoc_binary`` installs in the docs environment, as it finds that
environment's ``sphinx-build``, and hands it to ``core/mdconvert`` as a
callable, with the ``link(url)`` callable that knows the docs project's
pages. So the module itself runs nothing and reads no file. ``item migrate``
rides the existing ``CLI --> WORKITEM`` arrow, and the existing ``WORKITEM --> ITEMS`` now also carries ``STORES``, the backends by name, and ``differences``,
the read-back. The new ``WORKITEM --> CNEEDS`` is the default target, the docs
project's items page. ADR-018 ruling 20 adds ``WORKITEM --> DOCSD``: where the
two backends' body formats differ (``core/items``' ``body_format``), the domain
asks ``domains/docs`` for ``item_body_converter``, the docs project's pandoc and
link rules wrapped around ``core/mdconvert.convert_prose``, and for
``unconverted_in``, the line of each construct the conversion left in the
staged store. The docs domain owns "Markdown into the docs project", so the
work-item domain borrows it rather than holding a second converter, as the
sweep borrows ``workitem`` and ``pipeline`` (``SWEEPD --> WORKITEM``). The import
is made at load: ``domains/docs`` imports no domain at load (its one
arrow to a domain, ``DOCSD --> GDOM``, is imported at call time), so there
is no cycle.

**Built (ADR-014 D12, increment 7a; :need:`DEC_ADR_014_I7A`).** ``CMIGRATE``
is ``cli/migrate``, ``store migrate --to store``'s sequence, in the CLI layer
for the reason ``cli/onboarding`` is: it joins the session and pipeline
domains, a store write and the host. ``CSTOREMIG``, ``core/storemigrate``,
owns what a move is, with no host and no session in it: the plan and every
refusal, read before anything is written (``plan_to_store``); the history,
``git fast-export`` of the moved paths re-aimed at a temporary ref on the
other home's HEAD and fast-forwarded onto (``retarget``, ``transfer``), which
serves both directions; the store leg's configuration and the repository
leg's commit; and the marker, ``<state root>/migrate.json``, naming the
session that is moving the project. ``MANIFEST -. CSTOREMIG`` is
``Manifest.locate`` naming that session when a store no longer lists the
repository mid-move (ADR-020 D3); ``SESSION --> CSTOREMIG`` writes the marker
with the session's ``migrate`` field and clears it when the move finishes or
is abandoned. ``CSTOREMIG --> CSYNC`` is ``standing``: a target store behind
or diverged from its remote refuses the move, and nothing is pulled.
``CMIGRATE --> CC`` reads the committed wiring before the move, takes it out
of the session's worktree for the repository leg, and installs it again as
``local`` once that leg has landed (``finish``, from ``session merge`` and
``session resume``), never before, so nothing fires twice.

**Built (ADR-014 D12, increment 7b; :need:`DEC_ADR_014_I7B`).** ``store
migrate --to repo`` runs over the same arrows the other way.
``CMIGRATE --> CSTOREMIG`` gains ``plan_to_repo`` (the plan, the
materialised ``.claude/invariant.yaml`` and every refusal of that
direction, the placement checks shared with ``--to store``),
``lay_repo_leg`` and ``commit_repo_leg`` (the records' history carried from
the store onto the session's branch, the manifest, the committed wiring)
and ``remove_from_store`` (this repository's block and records out of the
store, its own level untouched). ``CMIGRATE --> CC`` gains the local
wiring's paths (``local_wiring``), its committed form written in the
session's worktree with each file edited since the local install carried
as edited (``commit_local``), and, once the merge lands, its settings
entries and exclude lines retired, the files now tracked
(``retire_local``). ``CMIGRATE --> CSTORES`` gains ``unlink_repo``, ``store
link``'s inverse, after the merge. ``CMIGRATE --> SPHINX`` is the content
folders and ``conf_excludes``, which reads a ``conf.py``'s literal
``exclude_patterns``: a ``conf.py`` at or above the docs project's folder
that does not exclude it refuses the move (ADR-020 D8), and the adapter is
handed in rather than imported by ``core/storemigrate``. ``CLI -->
CSTOREMIG`` is ``read_marker``: mid-move the main checkout finds neither
home, so ``session merge`` and ``session resume`` read the session's
worktree from the marker and resolve the project there, the merge still
run from the main checkout; every other command there refuses, naming the
session.

``CONBOARD`` is ``cli/onboarding`` (ADR-016 D4, D5, increment 2): ``init``'s
docs offers and the all-at-once plan, in the CLI layer because it joins
three domains and a store write, as ``cli/conformance`` sits there to drive
the CLI. It asks every question through ``CPROMPTS``, ``cli/prompts``, whose
``Prompter`` protocol the suite answers from a script; ``cli/main``'s
``_init_prompter``, and since ADR-017 increment 2 ``_questionnaire_prompter``
beside it, are the places a ``TerminalPrompter`` is made, and only
when ``prompts.interactive`` allows (no ``--dry-run``, no ``--json``, a terminal
on both sides). Since ADR-020's switch the docs step offers a location
within the home and no store of its own; the store is the home's, which
``place_store`` creates or links and writes the repository's block into
(``core/stores``' ``init_store`` or ``link_repo``, then
``write_store_settings``). The
plan reaches ``domains/docs.plan_deliverables`` for its lines and the session
and pipeline domains, through the CLI's context, for a session started
parked with a ``docs`` pipeline. ``CONBOARD --> GIT`` asks whether the base
carries the manifest (ruling 9).

**Built (:need:`ADR-017 <DEC_ADR_017>`, increment 1).** ``CQUEST`` is
``core/questionnaire``'s reading half (D1, D2). ``CQUEST --> QCAT`` is the
shipped catalogue, ``data/questionnaire/catalogue.yaml``: sections of
questions, each over one manifest key, and the four steps the engine asks by
code (``home``, ``commands``, ``docs``, ``store``; ``home`` since ADR-020's switch),
checked as it loads (``load_catalogue``).
``resolve`` answers each question with its default, the value the
configuration resolves to now, and that value's provenance label, both read
from the ``Manifest`` exactly as ``config show --provenance`` reads them, so the
two cannot disagree (``CQUEST --> MANIFEST``). It also gives the question's
current value at the target level, read from ``Manifest.levels``, the config
levels as read, lowest first, each with its label; the levels allowed to
hold its key, read off the rules the levels enforce at load (``CQUEST --> CHOME`` for what the user level refuses, ``CQUEST --> CSTORES`` for what a
pointer holds); and its choices, from the shipped profiles
(``manifest.profile_names``), the pipeline machines
(``core/machines.pipeline_ids``, the shipped machines and
``methodology.extra_machines`` of kind ``pipeline``; ``core/machines`` is not drawn
here, as for its other readers), the adapters, the privacy patterns and the
record locations. It prompts for nothing and writes nothing. ``CLI --> CQUEST`` is the one caller in increment 1: after a non-interactive ``init``,
its report lists each core question's resolved value and provenance
(``core_report``, ``render_report``) and, under ``--json``, carries them as
``configuration`` (cli.md, ``init``).

**Built (ADR-017, increment 2).** ``core/questionnaire`` gained its judging
and planning half. An answer is parsed by its kind (``parse_answer``), checked
against its choices, its path rule and, for a command, its shape
(``command_problem``), then resolved as the configuration it produces: a
``Draft`` holds the config levels as read with every answer so far placed at
its level and resolves them through ``Manifest.from_raw``, so ``validate`` judges
a typed value exactly as a hand-written one (``check``). ``route`` sends an
answer its level may not hold to the nearest level that may, with the note
that says so (D4), and ``plan`` turns the answers into the writes by level,
changed answers only, an inherited value at a level that sets the key
removing it there (D5, ruling 12). It still prompts for nothing and writes
nothing. ``command_problems`` is the one shape check, read by the questionnaire
at entry and by ``doctor``'s ``command shape`` row (ruling 13), which
``CLI --> CQUEST`` draws. ``CQUEST --> CSTORES`` also reads ``without``, the one
removal of a dotted key the writers share.

``CCONFIG`` is the ``configure`` plug-in, ``cli/commands/configure`` (``cli/configure`` until ADR-017 increment 3): it asks a run through ``CPROMPTS``, the level
(``ask_level``) and then the sections in catalogue order (``ask_sections``),
each entry re-resolved after the answers before it (``resolve_entry``), the
``commands`` step as one table and "change any?", and a step its caller
handles, ``docs``, handed in as a callable. A flag already given (``--profile``,
``--ecosystem``) is an answer checked like a typed one. Nothing is written
while asking; ``write_user`` applies the user level's share of the plan through
``core/home.write_user_defaults`` (``CCONFIG --> CHOME``), which keeps the
comment rule the store and repo writers keep and reaches ``core/stores``' write
pieces at call time (``CHOME -.-> CSTORES``, dotted: ``core/stores`` imports
``core/home`` at load). ``init`` (``CLI --> CCONFIG``) drives it, asks the home first (ADR-020
D4: ``home:location`` and the store step, in ``cli/main``), then the level,
offered as the home has them (``ask_level``'s ``exclude``: under the store
home, no ``repo``), then the docs step through ``CONBOARD`` at its place
among the core sections, and writes everything after the last answer: the
home's store first (``CONBOARD``'s ``place_store``, from the store as
planned, ``_PlannedStore``, which every question was asked over), the user
level, then the manifest under the ``repo`` home, whose body carries the repo
level's answers.

**Built (:need:`ADR-020 <DEC_ADR_020>` increment 3, the switch;
:need:`DEC_ADR_020_I3`).** ``init`` plans the store home before it writes:
``CLI --> CSTORES`` is ``plan_home_store``, which names the store it would
create or link, writing nothing, so a dry run names it and a refusal comes
first; ``CLI --> CSTOREMIG`` reads ``STORE_HOME_RECORDS``, the store
project's ``records`` that ``store migrate --to store`` makes too, and
``conf_readers``, the one reading of a root ``conf.py`` that would read
``invariant-docs/``, for the repository home not offered and for
``doctor``'s ``docs folder`` row. ``doctor``'s ``config home`` row reads
``find_store`` and ``read_pointer`` for a second home and ``marker_note``
for a half-landed move. The questionnaire's prompter comes from its
own seam, ``_questionnaire_prompter``, beside ``_init_prompter``, which answers
the docs step; both answer by ``prompts.interactive``.

**Built (ADR-017, increments 3 and 4; :need:`DEC_ADR_017_I3`,
:need:`DEC_ADR_017_I4`).** ``invariant configure`` and the scripted flags
(D7, D8) reuse ``CCONFIG``. The catalogue a run asks is
``core/questionnaire.catalogue(manifest)``: the shipped one with the levels'
``questionnaire`` block applied (``overridden``, D11). ``MANIFEST -.-> CQUEST``
is ``validate`` calling that same function at load, imported at call time
(``core/questionnaire`` imports ``core/manifest`` at load), so a level's
block that would be refused by a run is refused when the manifest loads,
and a question over ``docs.format`` with it (ADR-018 D11). ``CCONFIG`` asks
the advanced step after the core sections, "Configure advanced settings?"
(``ask_advanced``), then the review of where each answer goes
(``review``, over ``core/questionnaire.placed``): every answer that will be
written with its level, and any one moved to another level, re-routed by
``route`` and validated again (D3.3). The ``store`` step (``store_step``)
names the one placement, the home's store; ``init``'s records section
leaves the docs project's records to the docs step, and the record
locations follow the home.

``oracle/`` is the newest layer and the only one whose state is not a
project's. It sits below the CLI and beside ``domains/``, and the arrows into it
come from the CLI alone: **nothing in ``core/``, ``domains/``, ``adapters/`` or
``hosts/`` imports it**. This repository's own guidelines ruleset holds that as
the boundary rule ``layers.only-the-cli-imports-the-oracle``, checked at the
landing by ``guidelines.mechanical_clean``, which this repository's manifest
raises to ``block`` (``docs/guidelines/ruleset.yaml``, IDEA_031 A3 increment 9),
beside the import scan in
``tests/test_oracle_index.py`` that predates it. The
engine therefore works identically whether or not the oracle is ever used, and
the oracle can read every project without any project knowing it exists.
``OINDEX --> STORE`` reuses ``JsonStore``'s atomic write and advisory lock for the
user-level index, ``OINDEX --> MANIFEST`` is how a project's key is found — its
``state_root`` — and ``OINDEX --> GIT`` resolves a worktree's root to the main
checkout's spelling. The registration on SessionStart is wired in the CLI's
``hook`` command rather than in ``hosts/claude_code``, so the host adapter gains
no import and the "hosts reach the engine only through the CLI" rule is
untouched. See :doc:`oracle.md </architecture/oracle>` and ADR-007.

``CLI --> OATTN`` and ``OATTN --> STORE`` are the attention sidecar (ADR-007 D5,
D6). The writes run in the same ``hook`` command, for the same reason. The host
adapter turns each event into an ``AttentionSignal`` (a normalised fact, the
``NORMALISED_PAYLOAD_KEYS`` shape) and leaves it on ``ClaudeCodeHost.attention``.
A Stop also has a signal before any work runs, ``arrival_attention``, which the
CLI records before calling the handler (BUG_095). The CLI applies each
signal through ``oracle/attention`` to the hook's own ``JsonStore``.
That store is why the file lands in the project's state root, and why the
probe's inert store discards it. The gated CLI commands write a refusal the
same way. The host pid the record carries comes from ``claude_code_launch``
(``host_pid``, else ``find_host_pid``), which is the existing dotted
``CLI → CCLAUNCH`` arrow carrying two more names. The same ruleset rule and a
test both scan ``hosts/`` for oracle imports, so no ``hosts → oracle`` arrow can
appear unnoticed.

``OSCAN`` is the read the whole oracle rests on (increment 3), and its arrows
are all reads. ``OSCAN --> SESSION`` and ``OSCAN --> PIPELINE`` reuse the domains'
own record types and lookups over an ``InertStore`` (``OSCAN --> STORE``) built on
the project's state root, so a scan answers with exactly what the domains
would say and can write nothing. ``OSCAN --> MANIFEST`` loads each project's
manifest from its recorded root, and ``OSCAN --> FSM`` is how a session's stage
is derived from the project's own session machine rather than from state
names. ``OSCAN --> GIT`` is ``git worktree list``, for leaked worktrees. ``OSIG --> OSCAN`` is the pure half: ``classify`` and ``recommend`` read the scan's rows and
nothing else.

What the oracle needs to know about Claude Code — which transcripts are a
project's, and whether a live pid is still ``claude`` — reaches it the way
telemetry reaches ``domains/stats``: the scan defines the shape it reads
(``HostProbe``), ``hosts/claude_code_launch`` implements it as ``ClaudeCodeProbe``,
and the CLI injects it (``CLI -. injects ClaudeCodeProbe .-> CCLAUNCH``). No
``oracle → hosts`` arrow exists either: the ruleset rule
``layers.oracle-never-imports-hosts`` forbids one at the landing, and
``tests/test_oracle_scan.py`` scans for one too (ADR-007 D11). ``CCLAUNCH --> CCTEL`` is the probe composing the
transcript reader that already knew the host's on-disk layout; it is an arrow
inside ``hosts/``.

``OWATCH`` is the oracle's only loop (increment 4). Its arrows are the tick in
order: ``OWATCH --> OSCAN`` and ``OWATCH --> OSIG`` scan and assess exactly as
``oracle list`` does, ``OWATCH --> OINDEX`` is the project list plus ``HomeStore``,
the home's store, through which the snapshot and the de-dup ledger are written
atomically and the ledger is locked, and ``OWATCH --> ONOTIFY`` is the seam an
alert leaves through. The watcher names a notifier protocol and never a
channel. The real channel, ``osascript``, needs AppleScript quoting, which
``claude_code_launch.applescript_string`` already owns for ``session handoff``.
So the CLI hands that function to ``OsascriptNotifier``
(``CLI -. injects applescript_string .-> CCLAUNCH``), the same dotted injection
as the probe, and still no ``oracle → hosts`` arrow exists (ADR-007 D13).

``OGATES`` is the gate cache (increment 5), and the one place the oracle runs
the engine's own evaluation rather than reading a record. ``OGATES --> PIPELINE`` is ``evaluate_gates_by_destination``, the call ``pipeline gates``
makes, so the oracle cannot answer differently from the command it would
recommend; ``OGATES --> SESSION`` reads the session record the rules are handed,
and ``OGATES --> STORE`` is the ``InertStore`` both domains are built on, so a
rule path that writes writes nothing. ``OGATES --> MANIFEST`` loads the session
worktree's manifest, ``OGATES --> RULES`` is the ``Evaluated`` verdicts it
summarises, and ``OGATES --> OSCAN`` reads the rows it fingerprints. ``CLI --> OGATES`` and ``OWATCH --> OGATES`` are its two callers, through the CLI's
``_oracle_gates`` seam. The dotted ``OSIG -. reads the GateReport shape of .-> OGATES`` is a type only: ``recommend`` takes the report as data and stays pure,
and nothing the cache answers reaches ``classify``, so it can never raise an
alert (ADR-007 D8, D16). ``OGATES --> GIT`` is one call,
``git.without_optional_locks()``, around the evaluation: every git read the
rules make in a worktree a host is working in runs with
``GIT_OPTIONAL_LOCKS=0``, so it cannot take ``index.lock`` there. The scope is a
context variable inside ``core/git``, so the engine's own commands, which run
in their own turn and worktree, are unchanged. The scope is one layer of
``core/git.repository_env(cwd)``, the environment every git call the engine
spawns runs with: ``os.environ`` without the variables that locate a
repository (``REPOSITORY_ENV``: git's own ``rev-parse --local-env-vars`` less
the two carrying ``git -c`` settings), so the ``cwd`` a call is given always
decides its repository, even under a git hook, ``git bisect run`` or ``git
rebase --exec``. A ``GIT_INDEX_FILE`` lying in that repository's own git
directory, the temporary index git names to a ``pre-commit`` hook for ``git
commit -a`` or ``git commit <paths>``, is kept so the store's screen reads
the index the commit is made from; any other is dropped. ``SESSION --> GIT``
and ``CLI --> GIT`` carry it for the git they spawn themselves
(:need:`DEC_ADR_007_B174`). ``PipelineDomain.relpath`` is public for this reader:
the fingerprint watches the pipeline record's write time, and must name the
file the domain writes rather than a second spelling of it.

``OLAUNCHD`` is the LaunchAgent that keeps ``oracle watch`` running (increment
6). ``CLI --> OLAUNCHD`` is its only arrow: the module builds the plist with
``plistlib`` and runs ``launchctl`` through an injected runner, and imports
nothing else from the oracle. The plist runs ``python -m invariant oracle watch``, so the daemon is the CLI again rather than a new entry point, and no
arrow from ``OLAUNCHD`` to ``OWATCH`` exists. The CLI reaches it through the
``_oracle_installer`` seam, which the suite replaces (ADR-007 D17).

``OTUI`` is the dashboard (increment 7), and the only module in the library
that needs a dependency beyond PyYAML: Textual, the ``invariant[oracle]``
extra (ADR-007 D19). The arrow into it is dotted because the CLI imports it
only inside ``oracle tui``, so nothing else ever loads it, and a missing extra
is a usage error. What the dashboard decides lives beside it in two modules
that import no toolkit: ``ODASH`` (``OTUI --> ODASH``) chooses the document,
the watcher's snapshot while ``ODASH --> OWATCH``'s ``snapshot_status`` calls it
fresh, else an in-process scan, and turns rows into lines, naming them by
``recommend.row_label`` (``ODASH --> OSIG``). ``OACT`` turns a recommendation into
the step a confirm modal shows and dispatches it once confirmed. ``CLI --> ODASH`` is also ``oracle list``'s status flag, so the two surfaces spell it
once. The host facts an action needs, which variables are host markers and
how a terminal is opened, are ``claude_code_launch``'s, so the CLI hands them
to ``OACT`` (``CLI -. injects without_host_markers and the handoff launcher .-> CCLAUNCH``), the probe's shape a third time. A terminal step reuses the
``session handoff`` launch, its launcher seam and its successor watch, and no
``oracle → hosts`` arrow appears (ADR-007 D18).

``OCLOSE`` is ``oracle close-host``, the oracle's first destructive power
(IDEA_027 increment 6, ADR-009 D1, D15): the step a closeable leftover host
recommends, run like any other through ``OACT``. ``CLI --> OCLOSE`` is the
subcommand, and since BUG_100 also the handoff's detached closer
(``cli/host_close``), which ends its own host through the same
``end_then_close_tab``; ``OCLOSE --> OSCAN`` is the process shapes it checks and the
session row kind its binding check reads from a fresh ``scan_all`` and
``assess``. Every host fact and effect it needs, Claude Code's per-process
records and ``ps``, the signal, which app owns the window and the AppleScript
that closes the tab, arrives as ``HostSeams`` (``CLI -. injects the record reader, ps, SIGTERM and the Terminal tab closer from .-> CCLAUNCH``), the probe's shape once more, so still no ``oracle → hosts`` arrow.
Since ADR-042 (:need:`DEC_ADR_042_D2`, ruling 9) the seams carry SIGKILL too,
and the subcommand passes ``close_host`` the forced end's bound,
``oracle.chain.kill_after`` read from the project it runs in; the oracle reads
no setting for it, and no arrow changes.

``OWEB`` is the oracle's web page (IDEA_023, ADR-008), the first network
listener in the library. ``CLI --> OWEB`` serves it in the foreground. The
server binds only the Mac's Tailscale addresses and answers only paired
devices, every request with an answer: one whose handling raises gets a 500
naming the exception, its traceback goes to the web log, and a client gone
mid-answer is let go quietly (:need:`DEC_ADR_008_D25`). ``OWEB --> ODASH`` reads the document exactly as the TUI does
(``dashboard.load``) and draws its rows with ``dashboard.lines`` and its
``freshness`` rule. ``OWEB --> OSCAN`` is the row kinds it folds into a summary,
and ``OWEB --> OWATCH`` and ``OPAGE --> OWATCH`` are the staleness constants.
``OPAGE`` is the self-contained HTML. ``ODEV`` is the paired-device store under
the home: ``ODEV --> OINDEX`` is ``HomeStore``, the home's locked store, again.
``CLI --> ODEV`` is ``oracle web pair``, ``devices`` and ``revoke``. Address discovery
and the server are reached through two CLI seams the suite replaces, and the
web modules import neither ``hosts/`` nor Textual. ``OWEB --> OWACT`` is the
page's confirm-first actions (increment 2). ``OWACT --> OACT`` is the TUI's own
``step_for``, ``refusal``, ``describe`` and ``perform``, so the page adds a transport
and no rule. ``OWACT --> OSCAN`` is the stable row key the page names a row by.
``OWACT --> OHOME`` and ``ODEV --> OHOME`` are the owner-only files under the home:
the audit log and the paired devices, created private (ADR-008 D9–D14). The
action reaches the runner and the terminal launcher through the ``Actions`` the
CLI builds, so still no ``oracle → hosts`` arrow appears.

``OTALK`` is the host-neutral half of the page talking to running sessions
(ADR-029 D4); increment 1 is the read of a live window's last message
(ADR-009 D17). ``OWEB --> OTALK`` is ``SessionTalk`` and ``last_message``:
on a paired device's state read, the web server reads each live window the
panel names (``panel.excerpt_hosts``) and hands the panel the texts, never
the ``assess`` document. ``CCTALK`` is Claude Code's side, the transcript read
that stops at the first shape it does not know, built on
``CCTALK --> CCTEL``'s tail reader. ``CLI -. injects SessionTalk … .-> CCTALK``
is ``_oracle_talk``, the probe's shape again, so no ``oracle → hosts`` arrow.
Increment 2 adds the Conversation screen over the same arrow: ``GET
/api/session`` reads one row's live window through ``SessionTalk`` and serves
``talk.turns``, the newest 40 with Claude's tool calls as one line each
(:need:`DEC_ADR_029_D19`); the seam grows no method. Increments 3 to 6 add
``talk.Talker``, which types what a paired device sends, stops or answers
through the same seam. ``OPHONE`` is increment 6's record of every "always
allow" a phone gave (:need:`DEC_ADR_029_D54`): ``OTALK --> OPHONE`` adds the
one rule an always's receipt found, ``OWEB --> OPHONE`` lists and removes
them for the page, and ``CLI --> OPHONE`` is ``oracle web rules``, its
``remove`` and ``revoke``'s listing. Taking a rule out of Claude Code's
settings is the host's (``SessionTalk.remove_rule``), handed in by the CLI,
so ``OPHONE`` imports no host either.

``OTDRIFT`` is increment 7's view of drift (:need:`DEC_ADR_029_D57`):
``NotingTalk`` wraps the ``SessionTalk`` the CLI hands the page and the
``Talker``, forwards every call unchanged and notes in ``TalkDrift`` what a
read could not read, the host's reason and the Claude Code version, never a
session's text. ``OTDRIFT --> OTALK`` is the seam it implements and the
``Unreadable`` shape it reads. The CLI hands the ledger's report to ``OWSVC``
as a function, so no ``OWSVC --> OTDRIFT`` arrow exists, and ``doctor``'s
``oracle talk`` row reads it back from ``oracle/web.json``
(:need:`DEC_ADR_029_D59`).

``OWSVC`` is the loop the web page's LaunchAgent runs (``oracle web --wait``,
ADR-008 D15–D18): it waits for the tailnet, binds it through ``OWEB``, follows
it, and reports in ``oracle/web.json``, with what the page could not read
since ADR-029 increment 7; ``OWSVC --> ODEV``, ``OWACT`` and ``OINDEX``
are what ``web_status`` reads for ``oracle status`` and ``doctor``. It went
undrawn here when increment 3 shipped, though ``oracle.md`` had it. ``OTLS`` is
the page's HTTPS certificate (IDEA_026, ADR-008 D19–D24): ``OTLS --> OWEB`` is
the address discovery's own lookup for Tailscale's CLI and its runner, and
``OTLS --> OHOME`` the owner-only file the key is kept in. ``OWSVC --> OTLS``
keeps the certificate due and swaps a renewal into the listener, and ``CLI --> OTLS`` is the foreground's certificate, ``oracle web pair``'s https link, and
the ``_oracle_web_certificates`` seam the suite replaces.

``CONF`` and ``CREPLAY`` are the conformance harness's engine layer (IDEA_031 A1,
ADR-012 D11). A scenario is package data under ``CONFDATA``: a ``scenario.yaml``
(the manifest the replay runs under, its steps and its known answer) and a
``tree/`` that seeds a fresh repository. ``core/conformance`` loads and validates
one (``CONF --> CONFDATA``), reduces what a replay printed to a gate status per
rule per destination, compares that with the known answer and renders the
difference. Its first arrow into the engine, ``CONF --> RULES``, is ``get_rule``: a
known answer naming an unregistered rule is refused at load. Its second,
``CONF --> CVERD`` (A1 increment 4, A4 increment 7), is vocabulary only:
``PREDICATES``, the names a refused verdict submission gives (``pipeline``,
``submission``, ``shape``, P1 to P7), which a known answer's refusal may name
beside a rule, and the standing names (``missing``, ``stale``, ``engine``, and a
current verdict's status) a known answer's ``verdicts`` holds per step that
showed them. It never evaluates a rule or a verdict. Every status it reads is
one the CLI reported through ``pipeline gates --json``, ``pipeline advance --json``, a refused ``guidelines verdict --json`` or ``guidelines verdicts submit --json``, and ``guidelines verdicts show --json``, so the harness cannot answer
differently from the engine. A ``verdicts`` step submits its entries in bulk
from a file the replay writes beside the repository, never into it. The
replay drives the CLI, and ``core/``
knows nothing about the CLI, so it sits in ``cli/conformance``
(``CREPLAY -- drives in-process --> CLI``). It takes ``main`` as a parameter, so
its tests can put a recorder in its place. A replay strips every ``INVARIANT_*``
and ``CLAUDE_*`` variable, gives the oracle a home of its own, and keeps git
away from the machine's configuration, so two replays in fresh trees must
agree. The suite proves they do. It also drops every name in
``core/git.REPOSITORY_ENV`` (``CREPLAY --> GIT``), so a replay run from a git
hook or ``git bisect run`` seeds the scenario's repository, not the caller's
(:need:`DEC_ADR_007_B174`).

``CGUIDE`` is the guidelines ruleset (IDEA_031 A2, ADR-012 D3): a project's
coding guidelines as one YAML file, named by the manifest's
``guidelines.ruleset`` and read from that key alone by every reader (the
gates, the pin, render, ``show``, ``doctor``, the instruction-file block).
Its documented place is inside the docs project, ``ruleset_location``:
``<docs project>/guidelines/ruleset.yaml``, so
``invariant-docs/guidelines/ruleset.yaml`` for a new project, which ``init``
writes into ``guidelines.ruleset`` explicitly (:need:`DEC_ADR_020_D10`), and
``docs/guidelines/ruleset.yaml`` for invariant and any project whose docs
project is ``docs/`` (ADR-012 ruling 1). The docs project's folder is
``core/needs.docs_folder``: the resolved ``docs.needs.srcdir``, else the folder
above ``paths.docs``. That place is never a load-time default: a null
``guidelines.ruleset`` still means no guidelines. ``core/rules`` asks the same
two functions for the path each guidelines gate's fix offers
(``guidelines_example``), so a fix never names a ``docs/`` the project lacks. ``core/guidelines`` holds the
schema (version 1), the model (``Ruleset``, ``Guideline``, ``Check``) and the
validation, which collects every problem and refuses the ruleset whole, and
the content hash a pipeline pins at ``start``. All five check kinds are validated:
``engine``, ``pattern``, ``boundary`` (``forbid`` or ``only``, never both,
on the ``imports`` engine; or, in version 2, ``test`` on the ``fitness``
engine, :need:`DEC_ADR_032_I5`),
``cochange`` (``pair`` or ``registry``) and ``judgement`` (ADR-012's check-kind
amendment). A ``registry`` cochange names a registry file of invariant's own
format, which is read and refused with the ruleset, so a missing or invalid
registry fails the same gate. It reads those files and nothing else, and it
imports nothing from ``core/rules``: ``RULES --> CGUIDE`` is the one arrow, and
the registered rule ids an ``engine`` check must name are handed down as a
parameter rather than imported back up. So is the tree a registry path is
resolved against, which is the tree in hand. ``CGUIDE --> MANIFEST`` is
``project_relative``, so a target glob, a template's derived path, a
registry path and a registry entry's paths are spelled the way every other
declared path is, and one that climbs out of the project is refused, and
``glob_matches``, the one glob matcher. ``core/guidelines`` owns the one reading
of whether a file brings a rule into play (``matches``, ``path_exception``,
``meets``, moved down from ``core/findings`` in IDEA_031 A5 increment 1), so the
findings, the verdicts owed and the phase selection cannot disagree about it.
It also selects the rules a state sees (``select``, ADR-012 D7): a state's
roles map to rule phases (``ROLE_PHASES``, ``phases_for``; a state carrying none
of the selection's roles is a build state and sees design and always rules,
a review state sees review, landing and always, a landing or abandon state
nothing), and ``meets`` narrows them to a file scope. It is pure and reads no
history. ``guidelines.ruleset_valid`` is the
rule; it reads the ruleset from the tree in hand, answers N/A with no ruleset
configured, and fails, never skips, on one that is configured and does not
load. ``core/machines`` injects it at the landing state's entry only when a
ruleset is configured, so a project that has not opted in sees no change, and
``doctor`` prints the same verdict as a row.

Schema version 2 (ADR-032 increment 1a, :need:`DEC_ADR_032_D2`,
:need:`DEC_ADR_032_I1A`) is read beside version 1, which loads unchanged; a
version this build does not read is refused by its version alone, naming
the versions it reads, before any key is judged. Version 2 adds three things,
each parsed and validated here:

- **The layer map**, an optional top-level ``layers`` block: ``map``, the
  layers innermost first, each ``{id, title, paths, exclude, exceptions}``,
  and the block's ``severity`` (default ``blocker``), ``phases`` (default
  design, review and landing), ``evidence`` (``imports`` by default,
  ``judgement``, or ``fitness`` with the block's ``test`` selector, ADR-032
  increment 5), ``owner``, ``ruled`` and ``origin``. At load
  ``core/guidelines`` derives one rule per layer that maps files and has an
  outer layer that maps files: ``layers.<id>-depends-inward`` in section
  ``layers`` (declared for it when the ruleset does not), applying to the
  layer's ``paths`` minus its ``exclude``, ``check: {kind: boundary, engine:
  imports, forbid: <every outer layer's paths>}``, ``{kind: boundary, engine:
  fitness, test: <the block's test>}`` with ``evidence: fitness``, or a cited
  judgement with ``evidence: judgement``, its statement and fix written from
  the titles. A
  derived rule is a ``Guideline`` like any other (``layer`` names the layer it
  came from, ``layer_map`` the map), so the findings, the selection, the
  baseline and both rendered pages read it unchanged, and the pages add a
  "derived from the layer map" line. A layer with no ``paths`` derives
  nothing and the load carries the note "layer <title> maps no files", which
  ``guidelines.ruleset_valid`` prints in its detail without failing.
  ``covers`` is the one reading of "under ``applies_to`` and outside
  ``exclude``" that ``meets``, ``core/findings`` and ``core/rules``' file
  scans ask.
- **Three rule keys:** ``owner`` (``project`` or ``user``, default
  ``project``), ``ruled`` (``{by, date, reason}``, also on an exception) and
  ``origin`` (``{set, version, digest}``, twelve hex). An ``owner: user``
  rule, or the map when it is ``owner: user``, refuses at load an exception
  without ``ruled`` and a claim-form ``not_applicable_when``
  (:need:`DEC_ADR_032_D7`'s two load-time refusals); the commands, gates and
  submission refusals that enforce the rest of D7 are increment 2's.
  ``origin_digest`` is the digest a default rule's ``origin`` holds: over the
  rule as written into the project, its ``origin`` left out, keys sorted.
- **The pattern catalogue**, a top-level ``catalogue`` naming a file beside
  the ruleset (resolved from the ruleset's own folder, read through the same
  ``root`` or ``read`` a registry is). Its schema is invariant's (version 1:
  ``patterns``, each ``{id, name, family, intent, use_when, avoid_when}``, the
  family one of creational, structural, behavioural, enterprise or domain),
  validated and refused with the ruleset as a registry is (DN-A9), a
  duplicate id included. No ``catalogue`` key, no catalogue.

**Schema version 3 (:need:`ADR-033 <DEC_ADR_033>`, increment 1,
:need:`DEC_ADR_033_I1`)** is version 2 plus a top-level ``plugins`` block,
read only in version 3; ``plugins`` in an older file is an unknown key named
as a version-3 key. ``core/guidelines`` holds the block's model
(``PluginMap``, ``PluginHost``, ``Plugin``, ``PluginSource``, ``Slot``,
``Tier``, ``BuildProfile``, ``Namespace``, ``PluginRegistry``, ``Essential``,
``Approval``, ``DataPolicy``) and its semantic-version ranges (``SemVer``,
``SemverRange``), and validates it in the one pass that refuses a ruleset
whole: ids, ``requires`` naming a plug-in and free of cycles (named in
order), contributions to declared slots, namespaced offered slots and
entitlements, entitlements a tier grants unless ``runtime_only``,
``essential`` with its ruling and no entitlements, capabilities from the
block's vocabulary, external entries without paths, parseable ranges, build
profiles that keep what their plug-ins require, keep every essential plug-in
and stay within the SDK range, removal selector templates, registries and
namespace expressions, and a composition-root file named outright inside a
plug-in. An empty map derives nothing and is noted ("the plugins map names
no plug-in"). Both rendered pages end with a "Plug-in map" section. The
starter carries the block, empty, beside the judgement rule
``plugins.features-are-plugins``, both at ``origin`` version 2, and the
block's kit ``tests`` part is filled from the adapters' ``test_globs``;
``merge_defaults`` adds both to an existing ruleset, raising it to version
3. Later increments derive the block's rules, with two new check kinds
(``exists``, ``listed``); ``core/rules`` gains ``plugins.removal_proven``;
``domains/guidelines`` writes the user's rulings on the map; ``adapters/base``'
``Reference`` gains an external form for package imports. No new arrow.

**extends and resolves (ADR-033 rulings 27 and 28,** :need:`DEC_ADR_033_D26`,
:need:`DEC_ADR_033_D27`, :need:`DEC_ADR_033_D28`\ **; built as increment 9,**
:need:`DEC_ADR_033_I9`\ **).** A map
entry gains ``extends``, the list of plug-ins whose offered slots it draws in
(surfaces, never code: a child needing its parent's code also names it in
``requires``), and a build profile gains ``resolves``, the plug-ins it builds
without enabling (their code in, none of their own surfaces on), there only
for what a plug-in it enables requires. The same validation pass then refuses
a profile that enables a child without enabling every parent, one that keeps
a plug-in whose requirement it neither enables nor resolves, a resolved
plug-in required by nothing the profile enables, a resolved essential
plug-in, a plug-in both enabled and resolved, ``plugins: all`` with
``resolves``, an ``extends`` on a plug-in offering no slot the child
contributes to, and a cycle through ``requires`` and ``extends`` together.
``dependants_of``, and so the removal cascade and the runs a change owes,
follows both keys, and the removal test gains a fourth mode, ``resolved``,
for each plug-in another requires (``is_required``; none for an essential
one), whose build leaves out the plug-ins extending it (``extenders_of``).
All of it stays in ``core/guidelines``; no new arrow.

``CFIND`` is ``core/findings``, the evaluators of the mechanical guidelines
(IDEA_031 A3 increments 3 and 4, ADR-012 D4, D5 and the A3 rulings DN-2 to
DN-4 and DN-13). It holds ``Finding``, the ``fingerprint`` every pattern and
boundary finding and every exception is named by (the first twelve hex digits
of SHA-256 over the rule id and a kind-specific key, never a line number), and
the ``pattern``, ``boundary`` and ``cochange`` evaluators. It is pure: the file
bytes, the adapters' lexical mask, their references, what git knows about
the change (``History``) and, for a ``fitness`` rule, the answer of its test's
recorded runs (``Fitness``) arrive as callables, and it makes no file read and
no ``git`` call. ``RULES --> CFIND`` is the one caller, ``guidelines.mechanical_clean``,
which does every read from the tree in hand, over the changed files alone
(``_changed_set``). ``CFIND --> CGUIDE`` is the ruleset model it evaluates, and
``CFIND --> MANIFEST`` is the one spelling of a declared path (``project_relative``).
Its globs are matched through ``core/guidelines``' ``matches``, over the one glob
matcher (``glob_matches``, lifted out of ``core/rules``' ``_first_matching_glob``),
so a guideline's globs match exactly as every other declared glob does. A pattern matches each line of the masked text, one
finding per matching line. A boundary checks each reference a changed file
under ``applies_to`` makes against its ``forbid`` or ``only`` list; a
``fitness`` boundary (ADR-032 D3, :need:`DEC_ADR_032_I5`) asks instead for the
latest recorded run of its ``test`` selector over the tree in hand
(``fitness_answer``, pure over the ``test_runs`` records and the tree's
signature that ``core/rules`` hands in): passed is clean for every file the
rule covers, failed is one finding naming the test, with no fingerprint, so
no baseline holds it, and no such run is unanswerable, its fix the
``invariant pipeline test --selector`` line that records one. Only
``guidelines.mechanical_clean`` hands the runs in; the edit-time advisory and
the baseline scans do not, and leave a fitness rule unevaluated. A cochange
``pair`` triggers on a changed file under ``applies_to`` (``any``, ``added`` on the
branch, or an ``executable`` change through the adapters' ``executable_text``,
optionally narrowed by an added line matching ``when.match`` through the mask
its ``in`` names), and is a finding when what ``then`` names did not change with
it: a file satisfies ``then`` only when it is in the changed set and git shows
it changed, so declaring a file is not changing it. A cochange ``registry``
finding is a changed file listed in an open entry of its registry, as the
change leaves the registry, at the outcome the entry's class maps to and with
that class's fix. A cochange finding describes the change and not the tree,
so it has no line and no fingerprint, and no baseline can hold it (DN-4). A
file no adapter can mask, answer references for or reduce to executable text,
and a fact git cannot give, is a failing finding, never a pass (a file of a
kind that cannot import has no references, which is an answer, BUG_188,
:need:`DEC_ADR_012_B188`); a file that
is not UTF-8 is not text, so no pattern or ``when.match`` applies, and the
verdict names it. The rule fails on a new or unanswerable finding of a
blocker guideline, or of a registry class mapped to blocker, and reports a
warn finding inside a pass. It warns in ``loose`` and ``standard`` and blocks in
``strict``, and ``core/machines`` injects it beside the other guidelines gates at
the landing. The findings are printed in D5's record shape on the verdict
(``invariant check guidelines.mechanical_clean --json``), and kept only in the
landing's guidelines record (A4 increment 6, below).

``CFIND`` also answers a judgement rule's mechanical N/A conditions (A4
increment 2, ADR-012 D5 item 5, DN-A12), through ``na_answer``, as a
``NaAnswer``: true, false naming each file and line that makes it so, or
unanswerable naming why. ``no_added_match`` asks whether a line the change
added to a rule file matches its regex, through the mask its ``in`` names;
``no_executable_change`` asks whether any rule file's ``executable_text``
differs from the merge base's. The rule's files are A4's DN-3 set (``meets``):
changed files present in the tree, under ``applies_to``, not path-excepted.
Both read the change through the same ``_ChangeFacts`` the cochange ``pair``
trigger reads it through, so "its executable code changed" and "an added
line matches" mean one thing in both. A fact git or an adapter cannot give is
unanswerable, never true; a file that is not UTF-8 has no added line to
match and is named. ``ruleset_valid`` refuses a ``no_added_match.in`` of ``code``,
``comments`` or ``strings`` unless a configured adapter offers ``mask``, as it
refuses a cochange ``when.in``.

The ratchet (A3 increment 5, ADR-012 D6) is ``CFIND``'s too, as arithmetic
only: ``ratchet`` takes the findings and the baseline entries ``core/rules``
read, and for each (rule, path, fingerprint) of a touched file, F findings
against N recorded give min(F, N) ``baselined``, never counted, F - N new, and
N - F stale. A baselined finding does not block whether or not its file is
touched (ruling 5); a cochange finding has no fingerprint, so it is never
baselined (DN-4). Stale entries are named in the verdict's detail and do not
fail it; failing them is ``guidelines.baseline_only_shrinks``' (DN-5, below).
The baseline's format is ``CGUIDE``'s
(``parse_baseline``, ``render_baseline``, ``baseline_rule_problems``): one entry
per line, ``rule-id  path  fingerprint  count``, read in full or not at all,
so a line that does not parse, a duplicate, a path outside the project, a
rule the ruleset lacks and a rule that is not pattern or boundary each fail
every gate that reads it rather than shrinking the record. ``core/rules``
reads it from the policy tree (``load_baseline``), as it reads the ruleset.
With ``guidelines.baseline`` null there is no baseline, and every pattern or
boundary finding is new (DN-1).

``guidelines.baseline_only_shrinks`` holds the baseline to D6's "only shrinks"
(A3 increment 6). It compares the baseline in the change with the base
branch's committed copy, read through git at the merge base, at the path the
base's own manifest names, so pointing the key at a new file is no amnesty.
The base's manifest is read where the project's level lives
(``Manifest.location``): in a store project the store's ``invariant.yaml``,
read with the guidelines records kept in the store at the commit where the
session's first docs-lock span began, or at the store's HEAD when it held
none, and missing there is a failure (ADR-014 D9, increment 4c-2,
:need:`DEC_ADR_014_I4C2`). Renames stay the repository's: an entry names a
code path.
``CFIND``'s ``growth`` is the arithmetic: both sides keyed by where a path ends
up after the change's renames (``renamed_files``, DN-7), and an added entry or
a raised count is growth. ``core/rules`` admits growth only as DN-6 allows: the
base configured no baseline, or the entry's rule is absent from the base's
ruleset or has a different ``applies_to``, ``check`` or ``exceptions`` there,
compared through ``CGUIDE``'s ``definition_of`` on the validated model, never as
text. The base ruleset is parsed as the merge base held it, its registries
read there through ``parse``'s ``read`` callable. A stale entry fails it too
(DN-5), by ``ratchet``'s arithmetic over the touched files, with ``invariant guidelines baseline --prune`` as the fix. A base copy that does not parse, or
that git cannot give, fails it rather than admitting everything. It blocks in
every profile, and ``core/machines`` injects it at the landing entry only when
a baseline is configured beside the ruleset (``BASELINE_GATES``).

``RULES --> GIT`` carries the cochange kind's reads (A3 increment 4), each a
thin query that answers ``None`` when git cannot: ``merge_base``, the commit the
branch left its base at; ``exists_at``, whether a path was a file there, which
keeps "absent" apart from "unreadable", the two answers ``file_at`` merges;
``blob_at``, a path's exact bytes there, unstripped; and ``changed_lines``, every
file the change touched from the merge base to the working tree, with the
lines it added, untracked files counted whole. ``core/rules`` makes every one of
these calls, from the tree in hand, and hands the answers to ``core/findings``
as ``History``. A3 increment 5 adds one more, ``tracked_files``, every file the
index tracks, which ``guidelines baseline --record`` scans, and A3 increment 6
another, ``renamed_files``, every rename git detects from the merge base to the
working tree (old path to new), which ``baseline_only_shrinks`` and ``guidelines baseline --prune`` follow an entry through. ADR-032 increment 5 adds ``tree_signature`` of the tree in hand, asked once
and only when a ``fitness`` rule is evaluated, so its test's recorded runs
are read against the tree they ran over.

``GDOM`` is ``domains/guidelines``, the effects the ruleset has on the tree
(IDEA_031 A2 increment 3, ADR-012 D12). It is not an FSM, like ``stats`` and
``sweep``. It has two effects, ``guidelines render`` and the ratchet baseline
(below). Render writes the human checklist in ``docs.format``, whose first line is a managed marker holding the digest of the
rest (``<!-- invariant-managed: … -->`` or ``.. invariant-managed: …``). What the
text is belongs to ``core/guidelines``, which stays pure. What render would
write is the **render plan**, ``core.rules.plan_render``, and the domain writes
what the plan decided (``GDOM -- plan_render --> RULES``). The plan sits in
``core/rules`` rather than in the domain because a rule asks it too:
``guidelines.generated_current`` compares every generated output with the same
plan (A2 increment 5), so the drift gate and ``render --dry-run`` cannot
disagree about "current", and ``core/`` may not import a domain. The plan
reuses three answers rather than keeping copies of them: ``load_ruleset``
(through ``ruleset_or_refuse``), so render refuses exactly what the gate fails;
the policy tree (``guidelines_tree``, ``policy_relpath``), so the checklist
lands in the tree its ruleset was read from; and ``is_exempt_path``, so a
generated file can never sit where isolation would let it land unreviewed,
whether ``session.exempt_paths`` or a declared store would exempt it (ruling
13). It privacy-scans the rendered text before anything is written, through
the existing ``RULES --> PRIVACY``, and a finding refuses the render whole.
In a sphinx-needs docs project (``docs.format: sphinx`` and a source directory
in the tree) the plan has a third output (ADR-018 D12, increment 4):
``<srcdir>/rules.rst``, the rules as needs of the ``rule`` role's type
(``render_rule_needs``), with the managed marker, checked, scanned and named
current, stale or edited exactly as the checklist is, and read by
``guidelines.generated_current`` with it. Where the ruleset names a
catalogue, a fourth output sits beside it (ADR-032 D5, increment 1a):
``<srcdir>/patterns.rst``, the catalogue rendered by ``render_patterns``
(``PATTERNS_PAGE``), one section per family and one label per pattern id, with
the managed marker, checked, scanned and named exactly as the rules page is.
Under the mandate a null
``guidelines.checklist`` is ``<srcdir>/checklist.rst``, beside it, where the
starter's toctree names both. ``CGUIDE --> CNEEDS`` is the need id a rule is
rendered as (``id_stem``) and whether a link is a need id (``is_need_id``).
``GDOM --> CGUIDE`` is what is left in the domain: ``render_checklist`` and
``split_managed`` for ``guidelines show``, and ``select`` and ``render_selected`` for
``guidelines show --phase`` (A5 increment 1), whose ``--touched`` scope is
``core/rules``' ``touched_paths``, the session's declared plus changed files
through ``_changed_set``, and in a store project the store paths changed since
the session started (``_store_since_start``, :need:`DEC_ADR_014_B142`). The CLI's write scope names this
class, generated files the manifest declares (cli.md, Conventions).

The second effect is the ratchet baseline (A3 increment 5, ADR-012 D6):
``guidelines baseline --record`` and ``--prune`` write the file
``guidelines.baseline`` names, and nothing else, from a plan ``core/rules``
decides (``plan_baseline``, the same shape as ``plan_render``, ``GDOM -- plan_baseline --> RULES``). ``--record`` scans every file the index tracks
under each pattern and boundary rule with the evaluator the gate uses, so a
record holds exactly what the gate then finds; ``--prune`` recomputes the
files the change touched and only ever lowers or drops, moving an entry
whose file the change renamed to its new path first (DN-7). The plan refuses
before any write: no ``guidelines.baseline`` (DN-1), a target outside the
project, exempt from isolation or another guidelines file, a rule that cannot
be baselined, a scan with an unanswerable file, and a privacy finding in the
text. The file carries no managed marker, and the engine never writes it at
the landing: the gates only read it.

The same render keeps one managed block, ``guidelines/index``, in each
instruction file (A2 increment 4, ADR-012 D3 and DN-C): the rule index plus
the ``always`` rules, capped by ``guidelines.injection.max_lines``, between a
begin marker holding the body's digest and an end marker. After the header
the body carries the engine's oversight paragraph (:need:`DEC_ADR_040_D2`),
held once in ``core/guidelines.OVERSIGHT``, never counted or cut by the cap,
and left out under ``guidelines.injection.oversight: false``; ``init``
inserts the block wherever a ruleset is configured (:need:`DEC_ADR_040_D3`,
``GuidelinesDomain.insert_index``). ``core/guidelines``
renders the body and reads the pairs back (``render_index_block``,
``find_blocks``, ``block_state``, ``replace_block``, ``append_block``), refusing a
malformed pair by line. The render plan decides the rest: a block is
inserted only on ``--insert``, a hand-edited one is skipped unless
``--overwrite-local`` (the ``classify_installed`` three-way rule), and every
output is decided and privacy-scanned before the first write, so a refusal
writes nothing. Which file a host reads as standing instructions is the
host's answer, so ``hosts/claude_code`` names it (``INSTRUCTION_FILES``,
CLAUDE.md). Nothing below the CLI imports a host, so the CLI supplies it as
``RuleContext.host_instruction_files``, the default of
``guidelines.instruction_files``, everywhere the plan can be asked: on every
rule context it builds (so ``guidelines render``, ``invariant check`` and
``doctor``), to ``PipelineDomain``, whose landing gates hand it on, and to the
oracle's gate cache (``CLI -. injects INSTRUCTION_FILES into the rule context, PIPELINE and OGATES from .-> CC``). ``guidelines show`` prints the checklist
text without writing it, and the capped block's last line points there.

``guidelines.generated_current`` is the drift gate (ADR-012 D3, "Drift is a
rule"; A2 increment 5). It asks the render plan what render would do now and
reports a checklist that is missing, stale or edited by hand, and a block that
is stale or edited by hand, each by file, with ``invariant guidelines render``
as the fix and ``--overwrite-local`` for an edited block. A block nobody
inserted is no finding. A refusal of the plan fails it too, since render could
not fix that drift. It only reports; nothing renders at the landing.
``core/machines`` injects it beside ``ruleset_valid`` at the landing entry when a
ruleset is configured, it warns in every profile (ruling 7), and ``doctor``
prints it as the ``guidelines generated`` row, which warns on drift and never
fails the diagnosis. ADR-012 D12 draws where the family sits.

The same plan answers whether the block's standing layer is missing (A5
increment 4, the A5 ruling D12). The plan carries the ids of the ruleset's
``always`` rules. When there are some and no instruction file holds a
``guidelines/index`` block, ``generated_current`` adds a note to its detail
naming the count, the files it looked in and ``invariant guidelines render --insert guidelines/index``, and does not fail on it: the turn index still
lists the always rules on every turn. ``doctor`` prints the same text as a
``guidelines always layer`` row that warns (``core.rules.always_layer_summary``).
A block that is present counts whatever its state, since a stale or edited
one is the gate's own finding. With no always rules, with a block present,
or with a plan that is refused, there is no row and no note. The files are
the plan's, so ``guidelines.instruction_files`` or the host adapter's default
on the rule context; with neither, the fix names that key. The core never
names a host's file.

The ruleset is pinned on the pipeline at ``start`` (A2 increment 6), as the
methodology is. ``PIPELINE --> RULES`` carries one more name, ``ruleset_pin``,
which reads the ruleset through ``load_ruleset`` from the tree in hand and
answers its path and digest, or why it could not be loaded; the record keeps
that answer, and the pipeline starts either way (ruling DN-D). A pipeline that
pinned one keeps the ``guidelines.*`` landing gates whatever the manifest says
later (``load_pipeline_machine``'s ``guidelines`` flag). The gate that compares
the pinned digest with the current one is ``guidelines.verdicts_complete``, for
verdicts (A4 increment 3, below). The pin governs every rule it holds: with the
tree moved off it, a verdict on a rule the change edited is refused and read as
stale, a rule the pin holds unchanged is judged against the pin, and a rule the
pin lacks against the tree (:need:`DEC_ADR_012_B115`). ``_verdict_facts`` reads
the pinned rules through ``_pinned_rules``: the pin's path at the base
``_base_trees`` names, through ``_base_rules`` with the pinned digest, so only
the pinned bytes count. See the state model, "Domain: pipeline".

``CVERD`` is ``core/verdicts``, the judgement verdict (IDEA_031 A4 increment 1,
ADR-012 D5 and the A4 rulings DN-1 to DN-12). A judgement guideline is
answered by a cited verdict submitted through ``invariant guidelines verdict``
or, in bulk, ``invariant guidelines verdicts submit``. ``core/verdicts`` holds the
record (``VerdictRecord``), the parsing of a submission and one pure check per
D5 predicate. P1: the rule is a judgement guideline, it can be judged against
the pin (DN-6; ``judged_against``, :need:`DEC_ADR_012_B115`: a rule the pin
lacks is judged against the tree, a pinned rule the change edited is refused),
the change meets its ``applies_to`` through a changed file
present in the tree and not path-excepted (DN-3), and the state is a
review-role state owing the rule (DN-2). P2: the evidence kinds the rule
allows. P3: each citation is a real range of a touched UTF-8 file, meeting an
added line for ``scope: diff`` (DN-4, DN-5). P4: each test is a selector a
recorded run named exactly, green for a pass (DN-8). P5: an ``na`` names a
declared condition; a claim is the agent's pick, and a mechanical one holds
only when the engine finds it true over the change (A4 increment 2). P6: the
note is capped by ``guidelines.verdicts.note_max_chars`` and privacy-scanned.
P7: a pass or ``na`` on a rule the user overturned is judged over a change that
differs from the one overturned (:need:`DEC_ADR_040_B203`).
It is pure (DN-1): the bytes, the added lines, the test runs, the pin, the
scan and the engine's answer to a mechanical condition arrive as ``Facts``.
``CVERD --> CFIND`` is two names: ``meets``, the one reading of DN-3 (a changed
file present in the tree, under ``applies_to``, not path-excepted), so a
judgement rule's globs match as a mechanical rule's do, and ``NaAnswer``, the
engine's answer P5 reads;
``CVERD --> CGUIDE`` is the ruleset model and ``digest_of``, the blob a citation
records; ``CVERD --> MANIFEST`` is ``project_relative``, the spelling a citation
must already have.

``core.rules.plan_verdicts`` is the one validation (``RULES --> CVERD``): it makes
every read from the tree in hand (the ruleset, the pin, the machine's roles,
``_changed_set``, ``git.changed_lines``, the pipeline's ``test_runs``, the privacy
scanner, and for the mechanical N/A conditions the reads and the change's
history ``guidelines.mechanical_clean`` hands ``core/findings``) and records
nothing. ``domains/guidelines``
performs the submit (``GDOM -- plan_verdicts --> RULES``) and records what the
plan accepted through ``PipelineDomain.record_verdicts`` (``GDOM --> PIPELINE``,
horizontal, on the ``stats --> session`` precedent) into the append-only
``evidence["verdicts"]``. A submission is recorded whole or refused whole,
every problem named per entry with its predicate and fix, exit 1 (DN-11).

``guidelines.verdicts_complete`` is the landing gate over those records (A4
increment 3, ADR-012 D5 "The gate"). It reads the same ``Facts`` the plan
gathers (``_verdict_facts``) and asks ``core/verdicts`` one question,
``standings`` (the second name ``RULES --> CVERD`` carries). ``owed`` is the set
of judgement rules the change owes a verdict: phases naming review, landing
or always (DN-2), met by a changed file present in the tree outside the path
exceptions (DN-3, ``meets``), so a deleted file owes nothing. A mechanical N/A
condition the engine finds true answers a rule itself and no verdict is owed
(D5 item 5); a pass or fail recorded on that rule is set aside, because the
gate is over applicable rules, and named in the detail. Every other owed rule
is answered by its latest record, read back as the submission it was
(``resubmitted``) and put through ``check`` again with every predicate but the
review-role one, which is submission's (DN-2). A cited file whose blob
changed, a recorded ruleset that is not the one the rule is judged against now
or a rule the change edited (DN-6), a test whose latest run is not
green (DN-8), a mechanical N/A no longer true, or a record that no longer
parses makes it stale, and stale is missing (D5, "Staleness"). An earlier
record is never brought back over a stale latest one. The gate fails on a
missing or stale verdict and on a current ``fail`` at blocker severity; a
``fail`` at warn is reported inside a pass. It is N/A with no ruleset or no
pipeline, fails on a ruleset that does not load and on a changed set that
cannot be established, and never reads the acting agent (D1 item 2, DN-12).
``core/machines`` injects it in ``GUIDELINES_GATES`` beside ``mechanical_clean``;
it warns in ``loose`` and ``standard`` and blocks in ``strict`` (ruling 7).

A grant naming a judgement guideline (A4 increment 5) is A3.7's grant, read
by this gate instead of ``mechanical_clean``: ``core.rules.guideline_grants``
splits the live grants by the guideline's kind, so each family gate reads and
names only its own, and ``guideline_family_gate`` is the one reading of which
gate a guideline's grant passes. ``core/verdicts.standings`` takes the grants
and marks each failing standing of a granted rule with the grant's reason
(``Standing.override``): no verdict, a stale one, a current fail, at either
severity (DN-9). The engine's N/A still answers the rule first. A verdict the
user overturned is passed only by a grant the user gave over that overturn
(:need:`DEC_ADR_040_B203`): ``core.rules.grants_over_overturn`` names those
grants by the ``over`` each carries, and ``standings`` takes them beside the
grants, so ``RULES --> CVERD`` carries one more name, ``overturn_in_force``. That
reading runs over the session's pipelines (``RuleContext.earlier_pipelines`` and
the running one) and the change now: the overturn stands until a pass or ``na``
is recorded over a change that differs from what was overturned (ADR-040 ruling
13), the change told apart by ``core/git.change_digest`` over the files it
touches. A marked
standing does not block, and ``unused_grants`` names each grant that passed
nothing. ``read_standings`` carries the grants and the unused ones, so the
gate and ``guidelines verdicts show`` print the same override. Both family
gates report what a grant passed in ``Verdict.overridden``, and ``cli/main``
spends from it on one path after an advance the grant decided. No new
arrow: ``RULES --> CVERD`` carries the grants as values.

A landing keeps what the family decided (A4 increment 6, ADR-012 DN-7).
``PipelineDomain.advance``, entering a state with the ``landing`` role
(``core/machines.LANDING_ROLE``), appends one entry to
``evidence["guidelines_landings"]`` in the same save that moves the state,
built by ``guidelines_landing`` from the verdicts that advance evaluated: each
``guidelines.*`` gate's outcome and level, the digest it judged against
(``Verdict.ruleset``), ``mechanical_clean``'s findings, ``verdicts_complete``'s
standings (``Verdict.standings``, each ``Standing.record``, the form ``guidelines verdicts show --json`` prints too), and each grant either gate read
(``Verdict.grants``), spent or held. Spent or held is
``core.rules.grant_outcomes``, which ``cli/main``'s spend asks as well, so the
record and the spend cannot disagree. That is the label on ``PIPELINE --> RULES``; no arrow is new. A refused advance records nothing, a forced one
records the same shape with ``forced: true``, and the record holds no clock
time and is read by no rule. See the state model, "Domain: pipeline".

``invariant guidelines verdicts show`` prints what that gate sees (A4
increment 4). The gate's reads are one function, ``core.rules.read_standings``,
and its verdict is ``standings_verdict`` over that read. The command asks the
same read through ``domains/guidelines`` (``GDOM -- read_standings --> RULES``),
so the two cannot disagree. Besides each owed rule's ``Standing``, the read
carries ``core/verdicts.unowed``: the recorded verdicts on rules the change no
longer owes, each with why, from ``not_owed``, which is also the reading ``owed``
asks. It writes nothing.

``DOCSD --> SCAFFOLD`` is the one piece of shipped text that is not a host
asset: the docs starter's templates, ``data/scaffold/sphinx/``, which ``init``
writes through ``domains/docs`` when ``paths.docs`` does not exist (ADR-018 D11,
increment 4; the Markdown ``overview.md`` starter of before is retired). They
are read by the docs domain rather than installed by the host adapter because
a project's docs are host-agnostic — the gate that reads them is
``core/rules``' — and they are shipped as files under ``data/`` rather than
strings in code for the reason the agents and machines are: text somebody
will edit by eye belongs where it can be read by eye.

Two arrows are still missing from this diagram and are **not** drawn here
because drawing them would assert something this document has not decided:
``claude_code`` imports ``ambiguity_message`` from ``domains/session`` and
``NO_PIPELINE`` / ``VIA_ACTOR`` from ``domains/pipeline``. Both are downward, and
both sit against the sentence "``hosts/`` … reach the engine only through the
CLI". Whether that sentence means "no ``domains/`` import at all" or "no driving
of the engine" is a question for whoever answers it, not for a diagram edit
made in passing.

The two ``domains → core/rules`` arrows are how a state machine's gates get
evaluated: a gate names a rule id, and the domain that owns the transition asks
the registry for the verdicts. ``PipelineDomain.advance`` has worked this way
from the start; ``SessionDomain._advance`` joined it when AUD-05 found the
session machine's gates were read by two hardcoded CLI call sites instead of by
the one function every transition passes through. ``MANIFEST → PRIVACY`` carries
two names. ``DEFAULT_PATTERNS``, the single authoritative default pattern set,
so the manifest's default and a bare ``PrivacyScanner()`` cannot drift apart
(AUD-15). And ``parse_allow``, so a malformed ``privacy.allow`` entry refuses the
manifest at load rather than at the first scan (manifest.md, Privacy allow).
The dashed ``PRIVACY → MANIFEST`` is the other direction of the same pair: a
path-scoped allow entry is compared through ``project_relative`` and
``glob_matches``, the one spelling and the one matcher every declared path goes
through, rather than a third copy of either. It is imported at call time, as
``MANIFEST → GIT`` is, because the module-level arrow already runs the other
way.

``SWEEPD`` and ``CSWEEP`` are the sweep (IDEA_032 increments 3 and 4, ADR-010 D4,
D6, D9): the whole suite run once on a cadence from the main checkout, its
findings filed and its own record committed. The split is the ``stats`` one.
``core/sweep`` is the arithmetic — the record type, the diff against the last
sweep, the settling of new reds by their isolated re-runs, the dedup and the
age — pure apart from reading committed records through ``git`` (``CSWEEP --> GIT``, ``git ls-tree`` and ``git show`` on a ref), so ``core/rules`` asks about the
last sweep without importing a domain. ``RULES --> CSWEEP`` is that question:
``sweep.fresh`` reads the last record on the session's base branch and its age,
and the advisory coverage verdict quotes that record's figure for each file.
The target matrix (ADR-041 D3, D4, :need:`DEC_ADR_041_I3`) adds no arrow out
of the sweep: ``SWEEPD`` reads the targets through the manifest it already
holds, runs each leg through the same seam and reads an integration leg with
its ecosystem's adapter, and ``RULES --> CSWEEP``
gains ``owed_legs``, the owed runs read back through the records. The dashed
``MANIFEST -.-> CBUILDS`` is the schedule's refusal asking which ecosystems'
builds are armed, imported at call time, as ``MANIFEST → GIT`` is, because
the module-level arrow runs the other way and a second reading of "armed"
would drift from the gate's. A further ecosystem's adapter is not looked up
by the sweep: the composition root injects an ecosystem-to-adapter callable,
``adapter_for``, into ``SweepDomain`` beside the runner
(``patterns.rst#enterprise.dependency-injection``), so the policy that runs
legs depends on a callable it is handed, not on the adapter registry.
``CSWEEP --> MANIFEST`` is one name, ``project_relative``, so ``paths.sweeps`` has the
one spelling every reader of it uses (``directory_of``), along with the cadence
and grace (``cadence_of``) that the domain's ``status`` and the rule both read.
The rule rides beside each scheduled gate because ``core/machines`` injects it
there by gate id (``Machine.inject_beside``), the by-id sibling of the by-role
injection docs-first uses. ``domains/sweep`` owns the effects,
and every arrow out of it reuses an owner rather than forking one.
``SWEEPD --> PIPELINE`` is the run-and-read seam increment 2 extracted
(``run_command``, ``measure_coverage``, ``joined_selectors``), so a sweep spawns and
reads the suite exactly as ``pipeline coverage`` does, refusals included;
``SWEEPD --> WORKITEM`` is ``list`` for the dedup read and ``new`` for filing;
``SWEEPD --> RULES`` is one name, ``sweep_below_floor``, the floor's own
``non_source``, ``coverage_exclude`` and baseline-ratchet policy, so a sweep and a
change cannot disagree about which file is held. ``SWEEPD --> PRIVACY`` scans
the record, the commit message and the filed items before the commit, and
``SWEEPD --> STORE`` is one lock under the state root that keeps two sweeps from
filing at once. ``SWEEPD --> GIT`` carries the preconditions (main checkout, a
branch, no tracked change) and the module's one write, ``commit_only``.

``WORKITEM --> GIT`` is the newest arrow into ``git`` and carries one call,
``resolve_commit``. A ruled closure (``item transition --ruling --evidence``)
records the commit a maintainer's ruling rests on, and a plain transition
(``--evidence`` alone, IDEA_052) the commit it rests on; the domain resolves it
to a full hash before anything is written: a name that is no commit here is
refused, because evidence nothing can check is an assertion with a field name
(IDEA_019). Like every other reader of the module it treats "git could not
answer" as a refusal, never as a pass.

The four arrows into ``git`` before it were drawn late. The module has been imported by
``core/rules``, ``core/manifest``, ``domains/session`` and the telemetry host since
long before this document named it — the narrowing discussion below even
appeals to "``core/git`` for the worktrees placed beside it" — while the diagram
and the component table, which this document calls the authoritative map, left
it out. A dependency a reader cannot see is one a design argues from without
being checked.

``RULES → GIT`` is the newest of them and carries the most weight, because it is
how a gate screens **what landed rather than what announced itself**.
``privacy.clean`` used to read only the payload of an edit tool, so a write made
through a shell — a heredoc, a ``sed -i``, a ``cp``, a generator emitting a
document — reached history unscreened while the gate reported that nothing in
scope had been written (BUG_027). Widening the list of tool names could not fix
that, because the next route is not a tool name either. Reading the *staged
content* at the commit does fix it, for every route at once, including the ones
nobody has enumerated: nothing in a staged blob records which tool produced it.
The same asymmetry as everywhere else governs the unanswerable case — a commit
whose staged content cannot be read FAILS, because this is the one gate whose
subject cannot be recovered afterwards. Nothing un-writes an identifier out of
a published history.

The dependency carries two later corrections of the same shape, both of them
about asking git the RIGHT question rather than a plausible one. ``git -C <other> commit`` names a different repository's index, and the gate read the
call's own and vouched for the commit anyway, so the repository is now resolved
from the command before either half of the rule runs (BUG_048). And a
transition hands the rule an empty payload, so at the review boundary named by
six machines it had no subject at all and screened nothing — it now reads what
this session would put into its base branch, through the same ``_changed_set``
union three other end-of-phase gates already use (BUG_047).

**Dependency rule:** arrows point down and never back up. ``core/`` knows
nothing about hosts or the CLI. ``adapters/`` know their ecosystem and nothing
about state. ``hosts/`` know their agent host, implement the protocols ``core/``
defines, and reach the engine only through the CLI. This is what makes the
Claude Code binding replaceable.

``core/ → adapters/`` is downward and therefore allowed, and it is how a rule
asks a question only an ecosystem can answer. ``coverage.meets_floor`` is the
case that shows the shape: an absent coverage row means either "never
measured" — the thing the gate exists to catch — or "nothing to measure",
which a bare protocol or an enum of cases can never escape. Only something
that knows the language can tell those apart, so the rule asks
``Adapter.carries_executable_code``, and an adapter with no opinion answers
``None``, which relaxes nothing. The rule keeps the policy; the adapter supplies
the fact. (``MANIFEST → adapters``, for command and rule-level defaults, is the
same arrow and predates it.)

What the adapter owes is a fact about the ECOSYSTEM: its language, and which
of its file kinds a compiler ever sees. The Swift one has been wrong about the
first half twice, in the same direction both times: it read a declaration as a
statement. A stored-property-only type was the first case
(BUG_025); a type-level constant — ``static let name = Notification.Name("…")``
in an extension — was the second, and the file that exposed it is seven bare
protocols and four such constants, absent from all ten targets of the consuming
project's coverage report. The discriminator is not "is there an initialiser"
but WHERE the binding lives: a ``static`` or global binding is emitted as a
lazily initialised global and earns no row, while an INSTANCE stored property's
initialiser is emitted into every ``init`` the type has and does. Anything the
reader cannot resolve to a literal — a call to a lowercase member, a value read
from another symbol, arithmetic, a closure — goes on meaning "carries code",
because this answer's asymmetry runs the same way as the rule's: a spurious
block is visible, and a file wrongly called inert passes unmeasured code in
silence.

The second half is coarser and was simply missing. That reader answers about a
Swift file's CONTENTS, so every other path answered "cannot tell" — correctly
refusing to relax, and leaving a consuming project blocked over ``Info.plist``,
a kind ``xccov`` cannot report on however it is written, in a change where the
property list was the load-bearing edit and the production Swift count was
zero (BUG_039). Both of the gate's own suggestions were dead ends: no test
clears it, and dropping the file from the declared set hides the change in
order to describe it. So the adapter now answers the kind question too, as an
**allowlist** of resource types — property lists and entitlements, strings and
string catalogs, storyboards and nibs, asset catalogs, build configuration
files — plus the directory bundles whose every payload is a resource, which is
the half that matters in practice: a touched path more often names a file
several components inside a catalog than the catalog itself.

A third table answers by exact file NAME, because some kinds carry their fact
in no suffix at all. ``Podfile`` has none and ``Podfile.lock``'s ``.lock`` says
nothing on its own, so a change touching CocoaPods' manifest was blocked with
both listed as unmeasured source (BUG_085). The table holds the dependency
manifests and lockfiles this ecosystem's resolvers read before a build —
CocoaPods and the Bundler that pins it, Carthage, SwiftPM's ``Package.resolved``
— and none of them is an input to any target. It names files and never
directories: what the manifests RESOLVE, under ``Pods/`` or
``Carthage/Checkouts/``, is vendored source ``xccov`` measures (BUG_041) and keeps
answering by its own kind. ``Package.swift`` is a manifest too, but it is Swift,
so it keeps the content reader's answer.

Four properties keep it as narrow as the reader beside it. Compiled kinds are
listed explicitly and tested first, so neither a later allowlist entry nor the
directory rule can reach a kind that list names. That guarantee is exactly as
wide as the list and no wider, which is worth stating plainly because it was
once written as though it were absolute: the C++ spellings ``.hxx``, ``.ipp``,
``.inl``, ``.cp`` and ``.c++`` were missing, and a compiled kind the table does not
name falls straight through to the directory rule (BUG_042). They are listed
now. The property is maintained by keeping the table complete, not by the
ordering alone.
An extension or file name absent from the allowlist answers ``None``, because inverting this
into "any extension I do not recognise is inert" is precisely the silent pass
the base ``None`` exists to prevent. Documentation and configuration
suffixes are deliberately absent from it: ``core/rules`` already holds ``.md``,
``.rst``, ``.json``, ``.yaml`` and ``.toml`` out of the changed-source set for every
ecosystem, and the same judgement written down in two layers is the
duplication that drifts.

And the fourth, which is about the QUESTION rather than the tables. The
directory rule is a statement about the project's own layout, so it is asked on
the **project-relative** spelling and abstains without one. Asked on an absolute
path it scans components above the repository root — a checkout that happens to
sit inside a directory named ``*.docc`` or ``*.xcodeproj`` would then relax the
coverage floor for every unlisted compiled file underneath it. Its neighbour
``is_test_file`` had been safe from this since BUG_019, but only because of a
comment at a call site in ``core/rules``; the guarantee lived where the
implementer could not see it, and the next ancestor-scanning rule written
walked into it. ``Adapter.carries_executable_code`` now takes both spellings and
says which answers which — the resolvable path for the reader that OPENS the
file, the project-relative one for anything reading a directory convention.

An absent row has a *third* cause, and it is about the project rather than the
file: the reporter was configured never to look there. A Python project setting
``[tool.coverage.run] source`` to its package directory can never produce a row
for a test file, so a session touching its own tests was handed a demand no
work could satisfy (BUG_019). That is the same seam and the same shape —
``Adapter.measured_scope`` supplies the reporter's configured directories, ``None``
means "cannot tell" and relaxes nothing, and ``coverage.meets_floor`` keeps the
policy of what to do about it.

The two questions must stay separate. A test file *does* carry executable code,
so answering ``carries_executable_code`` with ``False`` to relax the gate would be
a lie told to a rule — the exact failure the base ``None`` exists to prevent.
What is true of a test file is that nothing was ever pointed at it, which is a
different fact and now has its own question.

Note that ``measured_scope``'s asymmetry runs the *opposite* way to
``carries_executable_code``'s, because its answer is used to shrink what the gate
demands rather than to explain one file. Overstating the scope costs a spurious
block, which is visible; understating it excuses a file the reporter really
does measure. So an adapter that cannot resolve every configured entry must
answer ``None`` rather than the part of the scope it worked out.

A *fourth* question is about neither the file nor the project but the CHANGE:
a diff that rewrote only comments altered no line a coverage run could measure,
so the floor is asking it for work that cannot move the number being demanded
(BUG_026). ``Adapter.executable_text`` reduces a revision to what a coverage tool
would count, the rule compares the base and working revisions through it, and
``None`` relaxes nothing as before. It carries ``measured_scope``'s asymmetry, for
the same reason — reducing too little costs a spurious block, reducing too much
calls a real code change cosmetic. The Swift implementation is where that has
teeth: it must copy string literals VERBATIM, because the reader that answers
``carries_executable_code`` blanks their contents and would make ``"a"`` and ``"b"``
compare equal. The question takes the file's project-relative path, and an
adapter answers only for its own ecosystem's files. Without the path, the Swift
reducer answered first for every file in a project declaring ``swift_xcode``
before another ecosystem, read the single-quoted ``'http://a'`` in a Python or
TypeScript line as a quote and a comment, and excused a real change (BUG_103).
The Python implementation goes through ``tokenize``: comments, blank lines and
layout go, docstrings stay, so a comment-only Python edit is excused too and a
docstring edit is not (IDEA_031 A3.1).

Alongside it sits the one lever that is policy rather than fact —
``methodology.gates.coverage_exclude``, glob patterns a project states in its
manifest. Both hold paths out of the FLOOR and never out of the MEASUREMENT,
both run AFTER the no-row check so neither can hide a path-spelling mismatch,
and both name what they set aside in the verdict. An exclusion nobody can see
is indistinguishable from a gate that did not run.

That ordering is deliberate and it left a question nothing could answer. "Not
held to the floor" presumes a row exists to hold; a path that is not code at
all fails one step earlier, at the missing-row check, where ``coverage_exclude``
by construction cannot reach it. The engine answers that itself wherever it can
— prose, configuration, markup, stylesheets and vector art are held out of the
changed-source set for every ecosystem, and an adapter reporting a file
inert or a reporter's configured scope excluding it are both positive evidence.
What none of those reaches is a kind that is real source SOMEWHERE and an asset
HERE: a Swift project versioning Claude Design bundles beside the code they
specify was blocked by ``coverage.meets_floor`` on their ``.jsx``, on the bundle
directory itself, and on markup, with no manifest key that could say so and no
test anybody could write to clear it. ``methodology.gates.non_source`` is that
key. It is the project asserting what the engine cannot check, so it is applied
where the built-in suffixes are, it is empty by default, and every path it
holds out is named in the verdict with the pattern that spent it.

Extensionless repository metadata — ``LICENSE``, ``NOTICE``, ``CODEOWNERS`` and their
kin, matched by whole name — joins the built-in set, since no reporter in any
ecosystem has a row for one. ``docs.updated`` reads only part of this answer: the
prose suffixes, those names and ``non_source``. "Nothing could measure it" is the
coverage question; "nothing could make a diagram wrong" is the docs question,
and configuration and markup pass the first while failing the second (BUG_064).
It also shares one hold-out the coverage gate makes: a path a declared
ecosystem's adapter claims through ``is_test_file`` is the suite, not the
architecture it measures, so a fix confined to test code lands without an
architecture-doc edit, each such path named in the verdict (BUG_102).

A third lever answers a question neither of those can: the floor is right for
new code and wrong for old. A file months below it blocks a two-line, fully
covered, net-negative edit, so the gate refuses precisely the change that
improves it. ``methodology.gates.coverage_baseline`` names a recorded per-file
shortfall — the same idiom as ``scripts/arch_layering_baseline.txt`` — and the
floor is RATCHETED against it: at or above the record is a pre-existing
shortfall and does not block, below the record is a regression and gets its own
verdict rather than the floor's, and no record at all fails exactly as before,
because the relaxation must rest on evidence somebody wrote down. It is asked
LAST, of files the floor has already rejected, so a record cannot buy a pass for
a path with no coverage row and a stale entry cannot become a second, higher
floor for a file that already clears the first. A record read only in PART is an
error, never a smaller record: a dropped entry stops being enforced and stops
being honoured at the same time, with nothing in any verdict to say so.

A fourth lever answers a question about WHERE the floor binds rather than what
a path is or what it once measured. A consuming project ruled that one
development phase lands new, flag-off code under two subtrees on scoped suites,
with the floor advisory there and blocking everywhere else, and one full
coverage pass owed when the phase ends. Its only coverage lane was a full-suite
run, so a milestone touching nothing but the new code could not land without
that run or a force. Dropping the gate from the methodology, the way ``bugfix``
binds none, cannot tell shared code from new code, and was filed there as a
defect. ``methodology.gates.coverage_advisory_paths`` is the key. It splits the
touched source files, after the claims about what a path IS (``non_source``, the
built-in prose and configuration suffixes) and before any question about what
was measured, into ADVISORY and HELD:

.. mermaid::

   graph TD
       T["touched source files<br/>(after non_source and the built-in suffixes)"] --> C{"coverage.meets_floor<br/>on a sweep cadence?"}
       C -- no --> S{"under a<br/>coverage_advisory_paths glob?"}
       C -- yes --> K{"under a<br/>schedule.held_paths glob?"}
       S -- no --> H["HELD: today's floor, unchanged<br/>no-record and no-row blocks, trust checks,<br/>floor, coverage_exclude, ratchet"]
       S -- yes --> A["ADVISORY: never fails the gate<br/>(reason: the glob)"]
       K -- yes --> HF["HELD, and the coverage on record<br/>must be a FULL run"]
       K -- no --> AS["ADVISORY<br/>(reason: the sweep cadence)"]
       HF --> H
       H --> V{"anything held?"}
       V -- yes --> R["the held verdict, with every advisory file<br/>named: its figure, flagged under the floor,<br/>or not measured"]
       V -- no --> P["PASS with no coverage run required,<br/>naming the count and the reason: the key and the<br/>run still owed, or the cadence that holds the floor"]
       A --> R
       A --> P
       AS --> R
       AS --> P

The split happens on the way IN to the floor and the report on the way OUT, so
no branch of the held-file logic learned that advisory files exist — which is
the property that keeps every held-file guarantee intact. An advisory figure is
never invented: with no coverage recorded the file reads "not measured", with a
recording but no row it reads "no coverage row", and a run carrying an
overstating hazard says its figures may read high. The same ``_first_matching_glob``
over ``_declared_in_project`` reads all three glob lists, so they cannot disagree
about what a pattern names. A glob matching nothing is not an error at gate
time; a configured list is instead an ACTIVE EXCEPTION row in ``doctor``
(``core.rules.coverage_advisory_exception``, one wording for both readers),
informational for the reason the parked-session row is — the list is a
deliberate phase state, and its removal is what ends the phase.

A fifth lever arms the same split a second way. A consuming project ruled
that a change never runs the whole suite or whole-scheme coverage: a weekly
sweep does, and files what it finds. ``methodology.gates.schedule`` puts
``coverage.meets_floor``, ``test.all_pass`` and ``build.passes`` on that
cadence (ADR-010; ADR-041 D2, whose ``targets`` matrix the sweep builds). A
scheduled floor makes every touched file advisory except those under
``schedule.held_paths``, which stay held and must be measured by a full run, so
``_split_advisory`` is still the one place a file is classed and each advisory
entry carries its reason — a glob, or the cadence. The two arms exclude each
other at load: under a cadence every file is already advisory, so a
``coverage_advisory_paths`` beside it would load and do nothing. A scheduled
``test.all_pass`` keeps its logic and judges the change's scoped run, because a
scoped red is a real red; what moves to the sweep is only the claim that the
WHOLE suite is green. ``sweep.no_full_run`` reports a full run made on a change
anyway, exactly at the CLI and, through the adapter's ``test_scope_of``, at the
hook. What holds the evidence is ``invariant sweep run`` (``core/sweep``,
``domains/sweep``): a held file under the floor at a sweep, and not under it at
the last one, is filed as a drop, judged by the floor's own policy. How old
that evidence is, is ``sweep.fresh``, injected beside each scheduled gate: it
warns on no sweep or one past ``cadence_days + grace_days`` and never blocks,
and the advisory verdict names the last sweep's figure and commit for each
file it reports.

``SESSION → PLAN`` is the newest arrow into ``core/``, and it is drawn for the
reason ``SESSION → STATS`` is. The deliverable set a session owes is *stored* on
the session document and *mutated* by the domain, which owns the store, the
locking and the refusals — but the questions asked of it are arithmetic over a
list, and a rule will have to ask them. A rule lives in ``core/rules``, and
``core/`` may not import ``domains/``, so a plan reader inside the domain would be
a question the layer above cannot reach and the layer below may not. The
precedent is exact: ``core/stats.breakdown`` does the arithmetic that
``domains/stats`` renders.

``CLI --> PLAN`` is the second caller that arrow was drawn for. ``session plan show`` renders the checklist and ``session status`` and ``session list`` report how
far along it is, and all three read ``core/plan`` directly rather than through
the domain — the domain owns the mutations, and asking it to also own the
arithmetic would put a read-only question behind a store, a lock and a set of
refusals that have nothing to say about it. The CLI reaching past a domain into
``core/`` is downward and therefore allowed, and it is the same shape as
``CLI --> RULES``.

What that arrow must not become is a second renderer. ``core.plan.render_lines``
is the only place a plan is turned into lines, because the numbers it prints
are the numbers ``session plan done <n>`` takes, and two renderings of one list
is two chances for those to disagree.

One judgement in that module is worth naming here because it is the kind that
gets re-decided by accident. An **empty** plan is not a complete one — a
session with no deliverables is *unplanned*, not *finished* — and the obvious
inline spelling, ``done == total``, is ``True`` for an empty list. Written at three
call sites it would be written wrong at one of them, so it is computed once, in
``core/plan.progress``, and every caller reads the answer.

``core/store`` gained a responsibility that reads like a contradiction of its
own "never interprets the contents" and is not one: the round-trip contract
both per-session records honour, so that a build older than a field writes the
field back instead of deleting it (BUG_061, argued in the state model's
Storage layout). Preservation is the opposite of interpretation — the store
keeps those keys precisely because it cannot read them — and it lives here
rather than in the two domains because one rule written twice is two chances
for a build to honour half of it.

The two labelled arrows around ``stats`` — ``CLI -. injects .-> CCTEL``, dotted,
and ``CCTEL -- implements SampleSource --> STATS``, solid — are the same rule
applied to a case that could easily have inverted it (ADR-002 D2). Reading a host's
transcripts is host knowledge, and the arithmetic over what is read is not —
so ``core/stats`` declares a ``SampleSource`` protocol, ``hosts/`` implements it, and
the CLI injects the implementation. Had the domain imported the reader
directly, the arrow would have run ``domains → hosts`` and the binding would have
stopped being replaceable. The precedent is ``core/items``, which already defines
a model with pluggable backends.

``CLI -. launches and watches the successor through .-> CCLAUNCH`` is the same
shape as the telemetry injection and the newest dotted arrow: ``session handoff``
is the one command that STARTS a host process, and the CLI is where the
host-specific launcher — and the watch that proves the launch started
something (BUG_075) — is chosen and handed the plan. The domain never sees it — ``domains/session`` vets
the note, derives the next session's name and records the handoff, and the
launch is a value the CLI builds from those answers and passes down (ADR-005
D3). ``SESSION --> PRIVACY`` is drawn for that vetting: the note is scanned with
the project's own ``PrivacyScanner`` before it is recorded or handed to a host
whose transcript this library cannot scrub.

``CC -. reads the claim token named by .-> CCLAUNCH`` is horizontal, between two
modules of one host, and carries one name: ``HANDOFF_ENV``. The launcher sets
that variable in front of ``claude`` with a token naming the recorded note, and
``claude_code`` reads it back — from the environment the hook subprocess
inherited from its host — on the PostToolUse that binds the host's first
``session start`` or ``resume``, then asks ``domains/session`` to mark that note
claimed (IDEA_008, ADR-005 D6). One constant imported, rather than one string
spelled twice, because a launcher that writes a variable the reader no longer
looks for fails silently: the note just goes on being offered. The token's
FORMAT is not host knowledge and lives with the domain that parses it
(``handoff_token``); the arrow is dotted because what crosses it is a name, not
a call.

``domains/stats → domains/session`` and ``→ domains/pipeline`` are horizontal, not
upward. The join from a host session to an invariant session is knowledge of
*what a session is*, which this document reserves to a domain; putting it in
the CLI would have traded a documentation edit for an architecture violation.

The app the oracle's page becomes (ADR-045, accepted, not built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:need:`DEC_ADR_045` brings a second language in this repository: a Next.js
app, ``oracle-app/``, whose static export is kept in
``src/invariant/data/oracle_app/`` and served by ``oracle/web``. The Python
engine stays the only part that reads and changes projects
(:need:`DEC_ADR_045_D1`). The app has the same four layers and is held to the
same map (:need:`DEC_ADR_045_D14`). What would be added, by layer; every arrow
points inward or stays in its layer:

.. mermaid::

   graph TD
       subgraph ent["Entities"]
           CSET["core/settings: each setting's name, order and lock"]
           CVIEW["core/needviews: a diagram's elements and links, from the needs"]
           CRULINGS["core/rulings"]
           CNEEDS["core/needs"]
           CQUEUE["core/queue"]
           CRULES["core/rules: config.changes_signed"]
       end
       subgraph use["Use Cases"]
           DSET["domains/settings: plans, signs, writes, commits a change"]
           DDOCS["domains/docs: builds a project's pages for reading"]
           DSIGN["domains/signing"]
           DREC["domains/recordcommit"]
       end
       subgraph drv["Frameworks and Drivers"]
           CLI["cli: composes all of it"]
           WEB["oracle/web"]
           CONTRACT["oracle/contract: /api/v1, declared once"]
           FILES["oracle/appfiles: the export and its policy"]
           LINES["oracle/lines: what each stop is"]
           ODOCS["oracle/documents: kept builds, search, changes, notes"]
           CHAIN["oracle/chain"]
           SCAN["oracle/scan"]
           APP["oracle-app: the Next.js app"]
       end
       CSET --> CRULINGS
       CRULES --> CSET
       CVIEW --> CNEEDS
       DSET --> CSET
       DSET --> DSIGN
       DSET --> DREC
       ODOCS --> CVIEW
       ODOCS --> DDOCS
       LINES --> CHAIN
       LINES --> SCAN
       LINES --> CQUEUE
       WEB --> CONTRACT
       WEB --> FILES
       CLI -. injects the route groups into .-> WEB
       CLI --> LINES
       CLI --> ODOCS
       CLI --> DSET
       APP -- "HTTP only, typed from the contract's schema" --> WEB
       CQUEST["core/questions, core/questionstore: an agent's question, whole or refused"] --> CPRIV["core/privacy"]
       DQUEST["domains/questions: file, ask back, answer once; the AnswerChannel port"] --> CQUEST
       OQUEST["oracle/questions: the page's half"] --> DQUEST
       CASK["cli/commands/ask: invariant ask"] --> DQUEST
       HWIN["hosts: the window as a channel"] -. "implements AnswerChannel" .-> DQUEST
       OSPEECH["oracle/speech: a spoken answer, written down and read back (ADR-045 D23)"] -. "implements AnswerChannel" .-> DQUEST
       CLI -. injects the channels into .-> DQUEST

The queues, the questions, the settings, the documents, the signature, the
sessions and the reviews would each be a plug-in that owns its screen and the read behind it.
``oracle/webpage`` would go once the app can do everything today's page does
(:need:`DEC_ADR_045_D17`). The increment that builds a module adds its
component here.

Tasks side by side for a batch (ADR-046, accepted, not built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:need:`DEC_ADR_046` lets a project's queue run several entries at once for a batch the
user switches on. It would add ``core/parts``, ``core/numbers``, ``core/sharing``,
``core/landingturn``, ``core/heavyturn`` and ``core/room`` (Entities),
``domains/sharing`` and ``domains/landing`` (Use Cases), ``hosts/machine`` (Interface
Adapters) and ``oracle/batch`` (Frameworks & Drivers). The drawing, the arrows and the
patterns are in :need:`DEC_ADR_046_D20`. The increment that builds a module adds its
component here.

Component responsibilities
--------------------------

``core/``
~~~~~~~~~

.. comp:: ``core/fsm``
   :id: COMP_CORE_FSM

   **Owns:** Loading a declarative state-machine definition; validating a proposed
   transition; computing legal next states and pending gates; attaching gates
   to a machine by state role or beside a named gate, and, for a project's
   own steps, as entry gates of a state named by id (``inject_entry``,
   ADR-021 D2)

   **Never does:** Persist anything; know what a session or a bug is

.. comp:: ``core/store``
   :id: COMP_CORE_STORE

   **Owns:** Atomic, concurrency-safe JSON persistence under the state root; the advisory
   lock a read-modify-write holds, as ``locked`` for the cross-session registry
   and as ``lock`` alone for a caller that may write nothing, which is how
   ``domains/pipeline`` guards each pipeline record (BUG_107); the round-trip
   contract a persisted record honours in both directions; the inert variant
   (``InertStore``) that reads the state root and discards every write, for a
   caller that must run the real path and leave no trace (BUG_059)

   **Never does:** Interpret the contents

.. comp:: ``core/manifest``
   :id: COMP_CORE_MANIFEST

   **Owns:** Finding the project and its config levels (``Manifest.locate``, the only
   entry point, ADR-014 D2), and the questions asked of it
   (``is_project_root``, ``set_by_project``, and ``set_by_configuration``:
   a value set at the user, a store's or the repository's level, which arms
   a build, ADR-041 D1, :need:`DEC_ADR_041_I1`); parsing and validating the
   project manifest; merging profile defaults with per-rule overrides, and the
   user level's defaults below the project's own (ADR-014 D3, ruling 19),
   naming them (``user_level_values``); the ``docs.assess``,
   ``docs.onboarding`` and ``docs.adopt`` keys and their refusals,
   ``docs.adopt.source`` refused at the user level (ADR-016 D9, ruling 11); the
   ``records`` block, its refusals, and reading a ``store`` record's path keys
   against the store root (``RECORD_PATH_KEYS``, ``store_record_paths``,
   ADR-014 D1); resolving adapter selection; a coverage floor outside 0 to 100
   (ADR-017 D6); a ``methodology.gates.build_timeout`` that is not null or a
   positive number of seconds (ADR-041 D2); refusing a key it does not read, under ``agents``,
   ``guidelines`` and ``host`` alike; the one canonical spelling of a declared
   path (``project_relative``) that every rule comparing a target against a
   declaration goes through, and the one matcher of a canonical glob against a
   path (``glob_matches``); where the project's own level lives in its git
   tree (``Manifest.location``, a ``ManifestLocation``: the in-repo manifest,
   the store's ``invariant.yaml``, or the pointer alone) and what that file
   sets for this repository (``ManifestLocation.level``), which the base
   readers read instead of ``MANIFEST_RELPATH`` (ADR-014 D9, increment 4c-2);
   the ``targets`` block (ADR-041 D3, :need:`DEC_ADR_041_I3`): its refusals
   at load (``_validate_targets``), the declared targets in order
   (``Manifest.targets``, each a ``Target`` value object) and a leg's
   template filled as a command is (``Manifest.target_command``), and the
   refusal of a scheduled ``build.passes`` that no target's ``build`` holds;
   a target's ``device``, one placeholder ``vars`` or ``discover`` fills,
   refused at load when no leg template carries it, and which legs carry it
   (``Target.names_device``, ADR-041 D6, :need:`DEC_ADR_041_I6`);
   the ``steps`` section's refusals, asked of ``core/steps`` at load, a
   ``step.<name>`` id known once its step is declared, a step's level from
   its declaration below ``enforcement.rules`` (``rule_level``,
   ``rule_source``), and a step's command filled from ``vars`` and
   ``discover`` as a command is (``step_command``, ADR-021 D1, increment 1);
   the ``questionnaire`` block's refusals, asked of ``core/questionnaire`` at
   load (``overridden``, ADR-017 D11, :need:`DEC_ADR_017_I4`);
   the profile, levels and provenance as configured, before the
   environment's escapes (``configured``, ADR-021 D6, increment 3), the
   loosenings that carry no ruling (``unruled``), and the refusal of a
   ruling on a floored rule, asked of ``core/rulings`` at load; the ``queue``
   record and ``paths.queue``, ``records.queue`` taking ``records.backlog``'s
   value when no level sets it (``RECORD_FOLLOWS``, :need:`DEC_ADR_027_D10`);
   which records an in-repo project may keep in a data store
   (``DATA_STORE_RECORDS``, the queue alone, :need:`DEC_ADR_035_D4`), the
   refusal of any other ``store`` record in an in-repo manifest, and the
   data store's lookup at load, asked of ``core/stores`` only when such a
   record names one, through the user level by identity, refused unless the
   store lists the identity with an empty block, no level layered from it
   (``Manifest.data_store``, a ``StoreLink``, setting ``store_root`` while
   ``Manifest.store`` stays ``None``; :need:`DEC_ADR_035_D5`), and the
   records a clone without it cannot read (``unavailable_records``, the
   reason and the link command, :need:`DEC_ADR_035_D12`, increment 1);
   the ``oracle.chain`` keys and their refusals (:need:`DEC_ADR_027_D12`;
   ``daily_cap`` (null since ADR-038, no cap), ``prompt`` with the shipped
   default prompts, :need:`DEC_ADR_027_D19`, ``bind_wait`` and
   ``DEFAULT_CONTINUE_PROMPT``, :need:`DEC_ADR_038_I1`, ``kill_after``,
   :need:`DEC_ADR_042_D2`, ``failover``, :need:`DEC_ADR_042_D10`); ``host.window_model`` and
   ``host.forbidden_models`` and their refusals, each null for the host
   adapter's default (:need:`DEC_ADR_030_D2`); ``host.window_effort`` and
   ``host.tier_effort`` and their refusals of a wrong shape, each null for the
   host adapter's default (:need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_I1`);
   the agents defaults: ``guideline-judge`` in ``agents.library`` and
   ``agents.roles.judge`` empty, so the judge is installed everywhere and
   armed only where a level sets the role (:need:`DEC_ADR_040_I2`);
   ``oracle.reviews.days`` (default 14, a whole number of at least 1), the
   Recent reviews window (:need:`DEC_ADR_040_I3`)

   **Never does:** Read state; run commands; interpret a ``host.tier_map``
   value, or hold a list of model names or effort levels

.. comp:: ``core/rules``
   :id: COMP_CORE_RULES

   **Owns:** The rule registry: each rule is an id, a bound host event, an evaluation
   function, and a level; the guidelines render plan (``plan_render``,
   ``RenderRefused``), because ``guidelines.generated_current`` asks what
   ``guidelines render`` would write, and the one reading of
   ``guidelines.injection.oversight`` it and the verdict submission share
   (``oversight_lines``, ``oversight_on_submit``, :need:`DEC_ADR_040_D2`),
   which carries the judged sentence only where a judge role is configured
   (``judge_configured``, the one reading of ``agents.roles.judge`` it and
   ``agents.judge_agent_ran`` share, :need:`DEC_ADR_040_I2`); the role gates
   (``GATED_ROLES``: ``agents.design_agent_ran``,
   ``agents.review_agent_ran`` and ``agents.judge_agent_ran``, the last N/A
   where no judge is configured or no guidelines ruleset is,
   :need:`DEC_ADR_040_D6`);
   what a pipeline pins of the ruleset at
   ``start`` (``ruleset_pin``), read as ``ruleset_valid`` reads it; every read
   ``guidelines.mechanical_clean`` needs (the changed files from the tree in
   hand, their bytes, the adapters' masks, references and executable text, and
   the change's history from ``git``), handed to ``core/findings`` as
   callables; what the ruleset's load is handed besides the registered ids
   and the offered engines: the adapters' source globs and a callable listing
   the tree's files, which the plugins map's derived rules read
   (:need:`DEC_ADR_033_I2`), and the same listing handed to ``core/findings``
   for the ``exists`` kind, with ``--prune`` keeping a baseline entry at a
   folder that still exists (:need:`DEC_ADR_033_I3`); the verdict plan (``plan_verdicts``, ``VerdictPlan``,
   ``VerdictRefused``, A4 increment 1), every read D5's checks need gathered as
   ``core/verdicts``' ``Facts``, nothing recorded;
   ``guidelines.verdicts_complete`` (A4 increment 3), which reads the same
   ``Facts`` and asks ``core/verdicts`` how each owed judgement rule stands,
   through ``read_standings`` and ``standings_verdict``, the one read
   ``guidelines verdicts show`` prints too (``StandingsRead``,
   ``StandingsRefused``, A4 increment 4); reading the ratchet baseline in full
   or failing (``load_baseline``), what ``guidelines baseline`` would write
   (``plan_baseline``, ``BaselineRefused``), and ``doctor``'s summary of it
   (``baseline_summary``); the always-layer warning (ADR-012 A5.4, the A5
   ruling D12): when the ruleset has ``always`` rules and no instruction file's
   ``guidelines/index`` block carries them, ``doctor``'s row
   (``always_layer_summary``) and the note ``guidelines.generated_current``
   adds, both read from the render plan, whose instruction files are the
   manifest's or the host default the context carries;
   ``guidelines.baseline_only_shrinks``' reads of the base branch at the merge
   base (its manifest's two ``guidelines`` paths, its baseline in full or
   failing, its ruleset with registries read there) and the admission of growth
   DN-6 allows; the edit-time advisory (``edit_advisory``, ADR-012 A3.8), a
   projection of ``guidelines.mechanical_clean``'s pattern and boundary
   findings over one edited file with the ratchet applied, silent without a
   ruleset and never raising; the edit layer's statements (``edit_guidelines``,
   ADR-012 A5.3), the judgement rules the current state's phases select for one
   edited file through ``core/guidelines.select``, silent without a ruleset or
   with ``guidelines.injection.on_edit`` false, and never raising; the file
   scope guideline selection reads (``touched_paths``, ADR-012 A5.1), the
   session's declared plus changed files project-relative, through
   ``_changed_set``, and in a store project the store paths changed since the
   store leg's ``started_at_sha``, committed or not, spelled store-relative
   (``_store_since_start``; without the sha, the spans' paths and the
   uncommitted changes; unreadable, no file filter; :need:`DEC_ADR_014_B142`); the library agents' currency (``agents_currency``,
   ``AgentCopy``, ADR-012 A6.4), the one judgement ``agents.rendered_current``
   and the host's ``library agents current`` row give, over a host install plan
   handed in as a callable (``RuleContext.host_agent_plan``); the
   forbidden-model check (:need:`DEC_ADR_030_D3`, :need:`DEC_ADR_030_D4`):
   ``forbidden_entry``, the one case-insensitive substring comparison of a
   model against configured text, and ``RuleContext.forbidden_agents``,
   derived from the audit record before ``_without_audit`` removes it,
   against ``RuleContext.forbidden_models``, the list the CLI hands in; the
   role gates and ``test.new_test_fails`` fail on it, and ``evaluate``
   delivers that failure at ``block`` whatever the gate's configured level,
   through the verdict's ``floor`` (``_delivered_level``,
   :need:`DEC_ADR_030_D5`);
   the store's docs
   lock at a tool call (ADR-014 D5, increment 4b): ``store.docs_lock_held``,
   which refuses a Read or an edit of a store policy path whose unit the
   session does not hold, and ``docs.read_architecture`` counting, for docs
   kept in a store, only the reads whose ``docs_read`` row names a lease one of
   the session's spans ran under; ``docs_roots`` naming the store's main
   checkout for such docs; the changed set per leg (ADR-014 D9, increment
   4c-1, :need:`DEC_ADR_014_I4C1`): ``_changed_set(ctx, leg)``, the
   repository leg by default and the store leg (``_store_leg``) the commits
   inside the session's docs-lock spans, each kept to its unit through
   ``doclock.in_unit``, plus a held unit's uncommitted paths;
   ``docs.updated`` counting a store doc only when committed under a span
   whose lease and unit a ``docs_read`` row names, or new in that span;
   ``docs.diagrams_current`` reading the doc leg; the privacy review boundary
   scanning the store leg from the store's main checkout; and
   ``store.docs_lock_released``, the design state's exit gate in a store
   project, failing while the session's lease holds or waits for a unit;
   ``config.rulings_by_user`` (ADR-021 D7, increment 3), the ``pre-tool-use``
   rule refusing an edit tool call whose result adds or changes an
   ``enforcement.rulings`` entry in a file a config level is read from,
   asked of ``core/rulings``, and, since ADR-032 increment 2, a ``ruled``
   entry in the configured guidelines ruleset or the catalogue it names
   (``changed_ruled``), and, since ADR-037 increment 2
   (:need:`DEC_ADR_037_I2`), any change to the user config's ``signing``
   block (``changed_signing``) and every edit of the signed-ruling log
   beside the ruleset; ``guidelines.user_rules_ruled``, the ruleset
   compared with the base branch's copy read where the shrink gate reads
   the baseline's, asking ``core/guidelines.unruled_changes``, the plugins
   block included (:need:`DEC_ADR_033_I5`), and re-verifying each signed
   ruling the change adds (``core/guidelines.rulings_in``): its record in
   the log (``core/signingstore``'s ``RulingLog.records``), verified with
   the signer's key from the user config (``core/signing.verify_record``,
   ``core/home.signers_of``) and bound to the ruling
   (``core/guidelines.plan_holds_ruling``), :need:`DEC_ADR_037_I2`; the base branch's SDK version
   handed to ``core/findings`` as the ``SdkBase`` callable beside
   ``Fitness``, read the same way and only when ``plugins.sdk-semver``'s
   compat run is red; and
   ``guidelines.blocking_verdicts``, ``read_standings``' blocker standings
   judged at block (``blocking_verdict``), and since ADR-040 increment 4 a
   rule whose standing ``holds_any_severity`` (the user's overturn), its
   fix the standing's own ``fix`` (:need:`DEC_ADR_040_I4`); why a guideline
   takes no override (``guideline_override_refusal``, the one refusal), a
   verdict the user overturned on a rule the project owns included, the
   overturn standing on a rule over the session's pipelines
   (``user_overturn``, ``RuleContext.earlier_pipelines``), the digest of a
   session's change it is told by (``session_change``) and the held grants
   given over it (``grants_over_overturn``), :need:`DEC_ADR_040_B203`; ``plugins.removal_proven``
   (:need:`DEC_ADR_033_I4`), the removal runs a change owes
   (``core/guidelines.removal_owed`` over the changed set, the edited build
   profiles read against the base branch's ruleset where
   ``guidelines.user_rules_ruled`` reads it) each answered by
   ``core/findings.fitness_answer`` over the pipeline's ``test_runs``,
   ``removal_matrix`` (the matrix the sweep runs, the ruleset loaded from
   the checkout in hand), and the stale-matrix half of ``sweep.fresh``;
   the target matrix's halves of ``sweep.fresh`` (:need:`DEC_ADR_041_I3`):
   a last sweep with no ``builds`` where ``targets`` is declared, and each
   leg ``core/sweep.owed_legs`` finds owed past ``cadence_days +
   grace_days``, all joined into the one warning;
   ``build.passes`` (:need:`DEC_ADR_041_I1`), N/A when no build is armed
   (``core/builds.arming``) or when every touched path is outside the
   project's code (under a path a record key of the manifest holds, or in
   the docs project), else each armed ecosystem's latest build over the tree
   in hand answered by ``core/builds.build_answer``, and, scheduled on a
   sweep cadence, N/A naming the cadence and the last sweep unless the
   change touches ``held_paths`` (:need:`DEC_ADR_041_I3`); ``lint.clean``
   (:need:`DEC_ADR_041_I2`), N/A by the same code (``_code_change``), else
   each armed ecosystem's latest lint run over the tree in hand answered by
   ``core/lints.lint_answer`` against the files the change touches;
   whether a guideline is
   ``owner: user`` for ``invariant override`` (``user_owned_guideline``),
   :need:`DEC_ADR_032_I2`;
   the guidelines' two trees (ADR-014 D9, increment 4c-2,
   :need:`DEC_ADR_014_I4C2`): the policy tree a ruleset, baseline, checklist
   and registry are read from and rendered into (``guidelines_tree``,
   ``policy_relpath``; the store's main checkout under
   ``records.guidelines: store``) and the change tree a guideline is
   evaluated over (``change_tree``), and the shrink gate's base read where
   the project's level lives (``_base_trees``, ``_store_base``); a project's
   own steps as rules (ADR-021 D3, increment 1): ``step_spec``, the rule a
   declared step is, built from the manifest at each lookup and never added
   to the registry, which ``evaluate``, ``rule_spec`` and ``rules_for`` (what
   ``rules list`` and ``check`` read) consult; its verdict reads the latest
   run recorded over the tree the step judges, and runs nothing; an
   after-merge step's verdict is the hold on a merged session
   (``_after_merge_verdict``, ADR-021 D5, increment 2), judged at the
   session's merged commit, read from the step's record when the branch is
   gone and held, fail closed, when neither says it
   (:need:`DEC_ADR_021_B144`); ``privacy.clean``'s reading of a ``git commit``
   message (``_extract_commit_message``): every source git writes it from,
   each ``-m`` joined as git joins them, read, or the commit refused where
   the message cannot be read or git itself refuses the combination
   (:need:`DEC_ADR_024_D4`); docs-first ahead of the code
   (:need:`DEC_ADR_032_I3`): ``_structural_change``, the one reading of a
   structural change that ``docs.updated``, ``docs.area_documented`` and
   ``docs.ahead_of_code`` share; ``_store_docs_counted``, which store docs
   ``docs.updated`` counts, shared with the snapshot; ``design_snapshot``,
   the design documents differing from the merge base (paths and digests,
   the store leg in a store project) and whether structural source does,
   read for ``domains/pipeline`` to record; ``design_snapshot_notice``, the
   lines the advance that begins the build prints; and ``docs.ahead_of_code``,
   judging a structural change against the snapshots recorded where the
   build began (:need:`DEC_ADR_032_B169`);
   ``docs.plan_current`` (:need:`DEC_ADR_032_I6`), the plan page's queue
   part judged against the queue record's digest through
   ``core/queue.page_standing``, bound to no event and injected into no
   pipeline, reached through ``doctor``'s ``plan page`` row
   (``DOCTOR_ROW_RULES``)

   Since ADR-031 increment 7 (BUG_172): ``session.brief_accounted``
   (:need:`DEC_ADR_031_D17`), on the session machine's ``reviewed`` entry,
   asking the queue whether a started entry names the session and whether its
   ``brief`` holds; ``docs.increments_carried`` (:need:`DEC_ADR_031_D20`), on
   the landing entry, reading each accepted record the session declares or
   changes through ``core/docformat.rst_increments`` and the queue and backlog
   through ``core/queue`` and ``core/items``; a row ``rst_increments`` reads
   as ruled out of scope is owed to nothing (:need:`DEC_ADR_031_B177`).

   Since BUG_202 (:need:`DEC_ADR_042_D13`): ``session.no_machine_wide_kill``,
   the ``pre-tool-use`` rule that refuses a shell command ``core/kills`` reads
   as signalling processes by name or command line, and words what it would
   have reached and the way to one's own processes by recorded pid.

   Since ADR-037 increment 5 (:need:`DEC_ADR_037_D16`): the turn index
   reads the pinned rules when the tree moved off the pin and asks
   ``core/verdicts.refused_on_pin``, so the hook names the rules a verdict
   is refused on exactly as P1 refuses them; ``VerdictPlan`` carries the
   tree's digest and its ``pin_judgements``.

   **Never does:** Decide policy — levels come from the manifest; write a
   generated file (``domains/guidelines`` does); evaluate a guideline itself
   (``core/findings`` does); take a docs-lock unit (``domains/session`` grants
   one before the rule reads)

.. comp:: ``core/items``
   :id: COMP_CORE_ITEMS

   **Owns:** The work-item model and the pluggable store backends that read and write it;
   the ids a backend has spent across its open and declared closed store
   (``items.closed_path``), and minting from them; where a new entry is placed;
   the markup each backend writes a body in (``body_format``: Markdown, or rST
   for ``sphinx_needs``, ADR-018 ruling 20); which field names a backend
   cannot hold (``field_refusal``: on ``sphinx_needs``, the need directive's own
   options, :need:`DEC_ADR_023_D1`); the paths a backend writes
   (``store_paths``: the items path, a file or the markdown backend's
   directory; none for ``none``) and whether a project's item writes are
   committed where they are made (``commits_on_write``: ``items.commit_on_write``
   set and the project root the main checkout, :need:`DEC_ADR_036_D3`)

   **Never does:** Know an item's lifecycle, or which of its keys ``item new``
   may set — that is ``domains/workitem``

.. comp:: ``core/memory``
   :id: COMP_CORE_MEMORY

   **Owns:** Memory file schema, parsing, dedup detection, index generation, link
   validation

   **Never does:** Decide what is worth remembering

.. comp:: ``core/privacy``
   :id: COMP_CORE_PRIVACY

   **Owns:** Pattern-based detection of personal data in text; the exemption marker and
   how far it reaches; the structural excuses a match is judged by, each read
   from the match itself and the text right against it and never from the whole
   line (a row number, a duration word, an XML identifier, a scaled image name
   in the domain position, the portrait ratio as the whole of a quoted literal,
   the midnight bound); on the manifest's own path alone, a match exactly equal
   to a value its scoped entries declare (BUG_110); reading ``privacy.allow``
   into plain values and path-scoped entries (``parse_allow``,
   ``ScopedAllow``), and deciding whether an entry reaches a match at the path
   it was handed; the shape of a host's attribution trailer
   (``AttributionTrailer``), what a commit message's trailer block is
   (``trailer_block``), and skipping there, in ``scan_message`` alone, a line a
   declaration handed in admits (ADR-024 D1, D2)

   **Never does:** Know which files matter: which paths are scanned is
   ``privacy.scope``, decided by the caller, and a path reaches the scanner
   only to be compared with an allow entry; know any host's trailer, which
   reaches it only as an argument

.. comp:: ``core/git``
   :id: COMP_CORE_GIT

   **Owns:** Queries about the repository — worktrees, branches, the staged set and the
   bytes staged for a path, the tracked changes, the files committed under a
   directory at a ref, the commit a revision names, and for the cochange kind
   the merge base (``merge_base``), whether a path was a file at a revision
   (``exists_at``, absent kept apart from unreadable), its exact bytes there
   (``blob_at``, which the queue move's plan also reads, ADR-035 increment 5)
   and the lines a change added from the merge base to the
   working tree with untracked files counted whole (``changed_lines``), and
   one digest of those same files by path, content and executable bit, the
   change itself whatever is committed (``change_digest``,
   :need:`DEC_ADR_040_B203`); every
   file the index tracks (``tracked_files``), for ``guidelines baseline
   --record``; every rename git detects from the merge base to the working tree
   (``renamed_files``), which a baseline entry follows (DN-7) — plus three
   writes, each named as such: ``commit_only``, the sweep's own commit of
   exactly the paths it wrote; ``commit_changed``, ``commit_only`` of only
   those of the given paths ``changed_under`` reports, answering why not as
   a value and never raising (a data store's queue commit and a backlog
   write's commit in the main checkout, ADR-035 D6, :need:`DEC_ADR_036_D2`); ``set_local_config``, one key of the local git
   config (``invariant.id``, ADR-014 D4); and ``init_repository``, a new store
   (ADR-014 D2). For a store's sync (ADR-014 D7, increment 5a), four more
   writes, each named as such and each run with no prompt
   (``GIT_TERMINAL_PROMPT=0``, a batch-mode ssh) and, where it reaches a
   remote, a time limit that counts as unreachable: ``fetch``, ``clone``,
   ``fast_forward`` (never a merge) and ``rebase`` (aborted when it stops);
   and the reads they need, ``config_value``, ``remotes``, ``ahead_behind``
   and ``diff_text``. For a landing (ADR-014 D6, increment 5b), two reads:
   whether one commit is in another's history (``is_ancestor``, ``None`` when
   either names no commit), which checks a landing record against the store,
   and the commits of a range on given paths (``commit_lines``), which name
   what a forced abandon leaves landed. For a store's privacy screen
   (ADR-014 D8, increment 6): ``push``, the one write that publishes, with no
   prompt and the time limit, called only after the screen passed; the
   commits a push of a tip publishes (``commits_to_publish``, what the
   remote's tracking refs reach left out), the paths a commit adds or
   changes (``commit_paths``), its message (``commit_message``) and one
   value of the local config alone (``local_config_value``). For a move
   between homes (ADR-014 D12, increment 7a): the files under given paths,
   tracked, untracked or ignored (``files_under``), every path ``git status``
   reports under them (``changed_under``), the history of those paths alone
   (``fast_export``), and two writes named as such, ``fast_import`` and
   ``delete_ref``; and, for ``--to repo`` (increment 7b), ``commit_only``'s
   ``force``, which adds a path ``.git/info/exclude`` lists, the local
   wiring committed. For a queue move's carry (ADR-035 increment 4), two
   writes named as such: ``reset_soft``, which moves the checked-out branch
   to a commit and leaves the working tree alone, and ``restore_paths``,
   which puts given paths back as a commit holds them in the index and the
   working tree, removing those it does not hold. The signature of a tree by content (``tree_signature``,
   ADR-021 D3, hardened by ADR-026 D1): the commit, ``git diff HEAD``, every
   untracked file git does not ignore by path, content and executable bit, an
   untracked symlink by its target, a submodule or an embedded repository by
   its own signature, and a tracked file git is told not to look at
   (``--assume-unchanged``, ``--skip-worktree``) hashed from disk. The
   environment every invariant git call runs with (``repository_env``,
   :need:`DEC_ADR_007_B174`): the caller's, without the variables that locate
   a repository (``REPOSITORY_ENV``), the hook's own temporary index kept
   when it lies in ``cwd``'s git directory, plus ``GIT_OPTIONAL_LOCKS=0``
   inside ``without_optional_locks``; the remote calls add no prompt and a
   batch-mode ssh on top

   **Never does:** Decide what an answer means; a question it cannot answer
   returns ``None`` and relaxes nothing; push anything a caller has not
   screened (``storesync`` screens first); let a caller's ``GIT_DIR``,
   ``GIT_WORK_TREE`` or their kin pick the repository instead of the ``cwd``
   it is given

.. comp:: ``core/shell``
   :id: COMP_CORE_SHELL

   **Owns:** Reading a shell command as bash would, without running it
   (ADR-025 D2): ``lex``, the words and operators of a command with quotes
   removed and expansions kept literal (BUG_132, BUG_136); ``git_options``,
   git's own options for one invocation, ``-C`` cumulative, the subcommand
   where they stop and a ``--git-dir`` or ``--work-tree`` held;
   ``working_directories``, the directory each command of a line runs in,
   moved only by a top-level ``cd`` or ``pushd`` in sequence and by
   ``git -C`` (ADR-025 D1); and ``commands``, the simple commands of a
   script (``SimpleCommand``, ``patterns.rst#domain.value-object``: its words
   with assignments, reserved words and redirections taken off, the
   substitutions its words hold, and whether it reads the one before through
   a pipe), a newline ending a command, comments and heredoc bodies left out
   (:need:`DEC_ADR_042_D13`)

   **Never does:** Run, expand or read anything; guess where bash's reading
   cannot be told from the text, which is answered as ``None``; decide what
   a directory means (placing a call is the host's, the commit route the
   rule's); know what a program's arguments mean, git's own options aside
   (the kill programs' are ``core/kills``')

.. comp:: ``core/kills``
   :id: COMP_CORE_KILLS

   **Owns:** Whether a shell command signals processes picked by name or
   command line rather than by a number (:need:`DEC_ADR_042_D13`, BUG_202):
   ``machine_wide``, a pure function from the command's text to a
   ``WideKill`` (``patterns.rst#domain.value-object``: the command, what it
   would reach in words, and a note where an option stands after the first
   pattern) or none. What the arguments of ``pkill``, ``killall`` and
   ``kill`` mean, what bounds a pick (a parent, a pid file, a process group or
   a session), which forms signal nothing, the listings a kill can be fed from
   (``pgrep``, ``pidof``, ``ps``), and the wrappers and shells a command can
   stand behind, each a table keyed by the program's name
   (``patterns.rst#gof.strategy``)

   **Never does:** Run, list or signal a process; split a command itself
   (``core/shell`` does); ask which system it is on; decide the level or word
   the refusal (the rule in ``core/rules`` does); claim to see what the text
   does not say (a script, a variable, another language)

.. comp:: ``core/pydeps``
   :id: COMP_CORE_PYDEPS

   **Owns:** Whether a Python environment holds what the installed invariant
   declares (ADR-007 D20): ``PROBE_SOURCE``, the stdlib-only probe an
   interpreter runs (its distributions, its PEP 508 marker environment, and
   the ``invariant`` distribution's requirements and ``direct_url.json``),
   ``probe_here`` and ``probe_argv`` to run it, ``read_probe`` to read its
   answer; the declared requirements, from the source ``pyproject.toml`` when
   the install is editable, else the installed metadata; a stdlib subset of
   PEP 508 requirements and markers and of PEP 440 specifiers; and
   ``check``, a ``DependencyCheck`` naming what is missing or outside its
   specifier, what it could not judge, and the repair command (the
   ``uv tool install`` line the venv's ``uv-receipt.toml`` reproduces, else
   ``pip install``)

   **Never does:** Run an interpreter or a command (the CLI runs the probe
   and hands the answer in); install or repair anything; fail a requirement
   it cannot read, which is named unjudged; judge an optional group whose
   distribution is absent

.. comp:: ``core/home``
   :id: COMP_CORE_HOME

   **Owns:** The user's home for invariant, ``$INVARIANT_HOME`` else ``~/.invariant``
   (``invariant_home``, which the oracle's ``oracle_home`` asks); the user
   level of the configuration, ``config.yaml`` (``load_user_config``,
   ``UserConfig``): its ``defaults``, its ``repos`` map, its
   ``store_naming`` and its ``chain`` block (``machine_cap``, the machine's
   own chain limit, :need:`DEC_ADR_027_D16`), each shape refused naming the
   file; a path spelled for a
   provenance label (``display_path``) (ADR-014 D3); writing the user level's
   ``defaults:`` (``write_user_defaults``, ADR-017 D5), merged, a key removed
   with its emptied parents, every other key kept, and never rewriting a file
   holding a comment: it answers the block to add by hand instead

   Since ADR-037 increment 1 (:need:`DEC_ADR_037_D2`): the ``signing`` block
   (``signers``, each ``{name, key_id, public_key, rp_id, added}``, and
   ``wait_minutes``), read and checked into ``UserConfig.signing``, and
   ``add_signer``, which appends one signer under the same comment rule.
   Since increment 3 (:need:`DEC_ADR_037_D13`): ``signing.revoked``, each
   ``{key_id, revoked}``, read and checked (a key both a signer and revoked
   is refused); ``revoked_of``; ``revoke_signer``, which moves a key from
   the signers to the revoked list under the same rule; and ``add_signer``
   refuses a revoked key or one registered already before it writes

   Since ADR-037 increment 7 (:need:`DEC_ADR_037_D22`):
   ``signing.minimum_model`` (one line of text) and ``signing.model_ladder``
   (distinct lines of text, lowest first), read and checked, and
   ``minimum_model_of`` and ``model_ladder_of``, each ``None`` when unset so
   the CLI takes the host adapter's

   **Never does:** Merge a level into a configuration (``manifest`` does);
   write ``repos:`` (``stores`` does, for ``store link``); resolve a store

.. comp:: ``core/stores``
   :id: COMP_CORE_STORES

   **Owns:** Stores (ADR-014 D2): the pointer (``read_pointer``, which refuses a policy
   key), which store a repo names (``find_store``: the pointer, then the user
   level by identity, then by local ID, ``StoreLink``), the store's levels
   (``store_levels``, ``read_store_manifest``), refused unless ``store.repos``
   lists the repo; a named store whose folder is absent refused as
   ``StoreAbsent``, a ``ManifestError`` its callers may tell apart (an
   in-repo project's data store reads it as not on this machine,
   :need:`DEC_ADR_035_D12`); naming under ruling 14 with its collision fallback
   (``plan_store_path``); the store ``init``'s store home creates or links,
   planned without a write (``plan_home_store``, ``HomeStore``, ADR-020 D1); and the link's writes, the user level's ``repos:``
   entry, ``invariant.id`` and the linked-identity index (``link_repo``,
   ``update_link``, ``init_store``); merging settings into a store's own level
   or one repository's block (``write_store_settings``, ADR-016 D4), refused
   for a repository the store does not list, and never rewriting a file that
   holds a comment: it answers the block to add by hand instead
   (``StoreWrite``, ``by_hand_block``); the same rule for an in-repo manifest
   (``write_repo_settings``, ADR-016 D7), which may append a block of its own
   to a commented file when it sets none of that block's top-level keys and the
   result reads back as the merge; ``init``'s own comment (``INIT_COMMENT``,
   shared with ``init``'s body) counting as none, the file rewritten merged and
   the comment put back (ADR-017 ruling 9); a dotted key removed from a level
   (``without``, ruling 12); the store a path lies in, read without a
   subprocess (``store_root_of``, ADR-014 D5, increment 4b), which the hook
   asks of a path no project claims; a pointer naming a remote, found through
   the user level's entry ``store clone`` registers, and a named store absent
   from this machine refused naming the ``store clone`` command (ADR-014 D7,
   increment 5a); ``store clone``'s registration of every repository a store
   serves (``register_repos``), all or nothing, refused naming an identity
   linked to another store; the link's inverse (``unlink_repo``, ADR-014
   D12, increment 7b), removing only an entry that names the given store;
   since ADR-035 increment 2 (:need:`DEC_ADR_035_I2`), ``commit_paths``:
   exactly the paths it is handed, staged by pathspec and committed in the
   store's main checkout through ``core/git`` with the store's hooks run
   (never ``--no-verify``), nothing when none of them changed, and the reason
   as a value, never raised, when git refuses; since ADR-036
   (:need:`DEC_ADR_036_D2`) it refuses a path outside the store and hands
   the rest to ``core/git.commit_changed``

   ``store.docs_lock`` is checked here at load through
   ``core/doclock.parse_docs_lock``, so an overlapping area is refused before
   any session takes a unit (ADR-014 D5, increment 4a)

   **Never does:** Merge levels into a configuration (``manifest`` does);
   clone, pull or push a store (``storesync`` does); know a host; hold the
   docs lock (``doclock`` does)

.. comp:: ``core/storesync``
   :id: COMP_CORE_STORESYNC

   **Owns:** A store kept in step with its remote (ADR-014 D7, increment
   5a): the ``sync`` settings, their ruled defaults (``SYNC_DEFAULTS``, layered
   into a store project only) and their check at load (``validate``,
   ``push_after_landing: true`` refused until increment 6); the pull
   (``pull``, ``Pull``): fetch, then behind fast-forwards unless an
   uncommitted change sits on a path the incoming commits touch, ahead
   carries on, offline warns or stops as ``sync.offline`` says, diverged
   stops, and ``--replay`` replays the unpublished commits on top unless a
   unit of the docs lock is held; the same-file check (``same_file_check``,
   ``Overlap``), ruling 9's stop, shared with the release, which is the
   pull with ``replay`` and no held units (D6, increment 5b);
   a clone's folder name (``clone_name``) and what a staged clone declares,
   each command and lane with its provenance label and the repositories it
   serves (``declared``); the push (``push``, ``Push``, ADR-014 D8, increment
   6): every outgoing commit screened by ``core/storescan``, the whole
   history while ``privacy.store.scan: false`` is present, and published
   only when the screen passed, which ``store push`` and push after landing
   (``push_after_landing``, no longer refused) run; a level's ``sync`` block
   read alone (``settings_of``), for a push run inside the store; where a
   store stands against its remote with nothing moved (``standing``), which
   ``store migrate`` reads before it writes into a store (ADR-014 D12,
   increment 7a)

   **Never does:** Resolve a conflict, or merge a file changed on both
   sides; run in a hook; push a commit the screen did not pass; scan
   (``storescan`` does); write the user level (``stores`` does); write a
   session record (``domains/session`` records ``store_pull``)

.. comp:: ``core/storescan``
   :id: COMP_CORE_STORESCAN

   **Owns:** A store's privacy screen (ADR-014 D8, increment 6): the store's
   own ``privacy`` block, at the top level of its ``invariant.yaml``, read as
   a commit (``screen_at``), the index (``screen_staged``) or the working
   tree (``screen_now``) holds it, with its scope defaulting to ``all`` and
   spelled store-relative (``StoreScreen``); ``privacy.store`` checked
   (``check_store_key``); the scans: each commit's content in scope and its
   message (``scan_commits``), the staged content (``scan_staged``), a
   message about to be written (``scan_message``), and what they found
   (``Screened``), an unreadable answer always a refusal, each message read
   with the host's attribution trailers it is handed, as ``core/privacy``'s
   ``scan_message`` reads them (ADR-024 D5); the commits a push
   publishes (``outgoing``), and the ``pre-push`` hook's reading of its refs
   (``pre_push``); the relaxation of ruling 10, honoured only while the store
   has no remote (``relaxation``, ``Relaxation``); the git hooks, their body,
   install through the store's local ``core.hooksPath`` and check
   (``hook_script``, ``install_hooks``, ``hooks_state``)

   **Never does:** Reach a network or push (``storesync`` pushes); decide what
   a finding means for a command (its caller refuses); overwrite a local
   ``core.hooksPath`` naming somewhere else; read the repository's privacy
   block for a store path; know any host's trailer, which reaches it only as
   an argument

.. comp:: ``core/storemigrate``
   :id: COMP_CORE_STOREMIGRATE

   **Owns:** Moving a project's records between its repository and a store
   (ADR-014 D12, increments 7a and 7b; ADR-020 D3): which records move and the paths
   they cover, the docs project's folder moved whole and a record whose path
   is absolute or outside the repository kept ``repo`` and named
   (``records_to_move``, ``docs_project``); the plan of ``--to store`` with
   the store's block, the manifest's own keys and ``records``, and every
   refusal, each named and none written (``plan_to_store``, ``ToStorePlan``,
   ``MigrateRefused``, exit 2): below the top level, outside a project, from a
   linked worktree, a store project, a manifest not committed or changed, a
   detached head, uncommitted changes on a path it would change, a docs
   project in a content folder (ADR-020 D8), a store that already lists the
   repository or a link elsewhere, a target path already in the store, a
   store file holding comments, a store behind or diverged, and a docs-lock
   unit another session holds; the history of paths carried onto another
   home's branch with the same relative paths, a fast-export stream re-aimed
   at a temporary ref with every ``data`` length honoured (``retarget``,
   ``transfer``); the store leg's configuration (``write_store``,
   ``commit_store``) and the repository leg's commit (``remove_from_repo``);
   the marker in the state root naming the migrating session and its
   worktree (``read_marker``, ``write_marker``, ``clear_marker``,
   ``marker_note``). Increment 7b, ``--to repo``: the placement checks
   shared by both directions (``_placed``); the records kept in the store
   and their store-relative roots (``records_to_repo``); the in-repo
   manifest that resolves what the store resolves, the store's own level
   overlaid by this repository's block less ``store``, ``records`` and the
   keys only a store project may set (``materialise``, ``STORE_ONLY``); the
   plan and its refusals (``plan_to_repo``, ``ToRepoPlan``): an in-repo
   project, the docs project a content folder or read by a ``conf.py`` at
   or above it that does not exclude it, uncommitted changes in the store's
   paths or its ``invariant.yaml``, comments there, a target path already in
   the repository, a wiring path git would not overwrite, an uncommitted
   pointer, a record another repository of the store shares, a docs-lock
   unit another session holds, and a store behind or diverged; the
   repository leg (``lay_repo_leg``, ``commit_repo_leg``, the pointer
   removed) and the store leg (``remove_from_store``). ADR-035 increment 3,
   ``--to store --records queue`` (:need:`DEC_ADR_035_I3`): the plan and its
   refusals (``plan_queue_to_store``, ``QueueToStorePlan``, or
   ``QueueAlreadyMoved`` when the own level already sets
   ``records.queue: store``): a store project (naming IDEA_053), a record
   outside ``DATA_STORE_RECORDS``, the own level not committed or changed, a
   queue file not tracked at HEAD, a target store listing the repository with
   settings or a home, a link elsewhere, a store behind or diverged, an
   unmarked ``plan.rst`` in the store, a move under way; the own level's
   ``records.queue: store`` as a line edit read back before use
   (``with_record_location``); the docs index without the starter's
   ``plan`` line (``without_starter_plan``), each file read at HEAD byte for
   byte (``core/git.blob_at``, never the stripped ``file_at``), so the edit
   keeps every byte outside its lines, the file's last newline included
   (:need:`DEC_ADR_035_I5`); the data store's
   ``invariant.yaml`` written and committed (``write_data_store``,
   ``commit_data_store``) and the repository leg's commit
   (``remove_queue_from_repo``). ADR-035 increment 4, the carry at the
   merge (:need:`DEC_ADR_035_I4`, ``carry_queue``, answering ``Carried``
   or raising ``CarryRefused`` with its step): the history of the roots from
   the base (``transfer``, only the commits since an earlier carry where its
   commits are still on both branches), the working bytes written and
   committed in the store (``core/stores.commit_paths``, ``Queue: carried
   over at the move``), the copy checked (``queue_differences``: the digest,
   ids and states in order, ``next``, ``mirrored``, unknown keys), the main
   checkout's working changes discarded; on a failure at any of the four,
   the store's branch and its copy of the roots put back to the commit
   before (``_undo``) and the working bytes held written back where step 4
   had removed them (``restore_working``, which the CLI also asks after a
   failed fast-forward); the page carried only where it lies beside the
   queue (``carry_rels``)

   **Never does:** Know a host or a session (the CLI sequences both); pull,
   push or replay a store (``storesync`` does); rewrite a path, merge a
   folder or write over a file; rewrite the repository's existing history;
   change a store's own level, which other repositories read

.. comp:: ``core/doclock``
   :id: COMP_CORE_DOCLOCK

   **Owns:** A store's docs lock (ADR-014 D5, increment 4a): ``store.docs_lock``
   checked (``parse_docs_lock``, areas that overlap refused naming both,
   ``read_config``); the unit a store path belongs to (``unit_of``: its area,
   else the file) and the one an argument names (``resolve_unit``, refusing a
   path outside the store or under a data record kept there, ruling 20); the
   lease record in the store's git directory and every change to it, each one
   locked write (``DocsLock``): ``acquire`` in key order, granting the free
   and queuing at the first busy unit, with ruling 21's back-off for a late
   unit; ``release`` handing each unit to its queue's head and taking what that
   lease waits for next; ``take_over`` of a stale lease with a reason;
   ``touch``, the heartbeat at most once a minute; ``staleness``, by the lease
   minutes or a dead host; ``wait``, blocking on a named pipe a hand-over
   writes to; ``units``, the holder, age and queue of each unit. A span's
   ``changed`` paths are read from the store's git, never from a trailer.
   Increment 4b: where a path a tool call names stands (``classify``:
   outside the store, a data record, ungoverned, or a policy path with its
   unit; ``policy_paths``, the docs and guidelines records kept in the
   store; the store's own ``invariant.yaml`` is a policy path, its own
   ``file:invariant.yaml`` unless an area declares it, :need:`DEC_ADR_014_B143`); one session's standing on one unit (``standing``); the on-access
   grant of a free unit that never breaks the global order (``grant_free``).
   Increment 5b: the held units a release would release, refused for a dirty
   one, read before the release's fetch (``releasable``).
   Since ADR-032 increment 6 the queue record's data paths include its
   plan page (``core/queue.plan_page``, imported at call time) where both
   are kept in the store (:need:`DEC_ADR_032_I6`).
   Hooks reach the lock on every tool call, so it costs no subprocess: the
   store's git directory is read from disk (``identity.common_dir_of``), and
   the rule and the session domain classify a path against ``read_config``
   before building a ``DocsLock``, which a path the lock does not govern
   never pays for

   **Never does:** Write a session record (``domains/session`` does); read a
   host's attention sidecar (``alive`` is injected); fetch or push a store;
   decide a tool call or gate a change (``core/rules`` does both)

.. comp:: ``core/identity``
   :id: COMP_CORE_IDENTITY

   **Owns:** A repository's identity (ADR-014 D4): normalising an origin URL
   (``normalise_origin``, the host lowercased, the path too on GitHub, GitLab
   and Bitbucket), the git common directory read from ``.git`` and
   ``commondir`` (``common_dir_of``), a git config file parsed
   (``read_git_config``), and the identity itself (``repo_identity``,
   ``Identity``), all without a subprocess; a fresh local ID (``new_local_id``)
   and its write (``write_local_id``, through ``core/git``)

   **Never does:** Follow a config ``include``, or apply ``insteadOf``; decide
   which store an identity uses

.. comp:: ``core/stats``
   :id: COMP_CORE_STATS

   **Owns:** Telemetry record types, the price table, the arithmetic, and the
   ``SampleSource`` / ``WatermarkSource`` protocols

   **Never does:** Read a transcript; know any host's on-disk format

.. comp:: ``core/plan``
   :id: COMP_CORE_PLAN

   **Owns:** Reading a session's deliverable set: the entries, the next number, how far
   along it is, and how to render it

   **Never does:** Change one; know where the list is stored, or that a session
   is what holds it

.. comp:: ``core/queue``
   :id: COMP_CORE_QUEUE

   **Owns:** The queue record (:need:`ADR-027 <DEC_ADR_027>` D2,
   :need:`DEC_ADR_027_D10`): its JSON format, read in full or refused naming
   what is wrong, an unknown key kept on the document and on each entry
   (BUG_061); the pure edits (``add`` with an id minted from ``next`` and
   never reused, ``remove``, ``move``, positions counted from 1) and the
   questions (``head``, the first queued entry; ``holding``, the open entry
   for a ``ref``); where a project's queue is (``queue_path``: a store
   record's joined path, else the repository's main checkout at the
   project's place); the edit under the state root's ``locks/queue.lock``
   with an atomic replace (``editing``); since increment 2, an entry's
   ``mode`` (``propose``), ``triage_of`` and ``retry_of``, and ``mark``
   (:need:`DEC_ADR_027_D20`); since increment 5, an entry's ``serves`` and
   ``blind``, the document's ``mirrored``, ``serving``, ``BACKLOG``, the
   backlog's rank (``rank_key``, ``natural``) and the reproduction's outcome
   words (:need:`DEC_ADR_027_D46` to :need:`DEC_ADR_027_D48`,
   :need:`DEC_ADR_027_D51`); since ADR-032 increment 6 the plan page
   (:need:`DEC_ADR_032_I6`): the record's digest (``queue_digest``, canonical
   JSON), where the page lives (``plan_page``: ``plan.rst`` in the docs
   project read against the main checkout, or no page and why), the page's
   text (``render_page``: the managed marker through ``core/guidelines``, the
   queue's digest, the entries with each linked item a ``:need:`` reference
   or plain text, then the open sessions' plans through
   ``core/plan.render_lines`` as of a date it is handed; ``SessionPlan``),
   the digest a page names (``page_digest``), and how a page stands against
   the record (``page_standing``); since ADR-031 increment 3
   (:need:`DEC_ADR_031_I3`) an entry's ``rank`` (``{tier, priority}``) and
   ``placed`` (``rank``), ``USER``, a free label's rank (``label_key``),
   ``LAST``, and ``ranks_after``, which compares two ranks, by tier and
   priority only where either side is a label

   Since ADR-031 increment 7 (BUG_172, :need:`DEC_ADR_031_D17`,
   :need:`DEC_ADR_031_D20`): an entry's ``increment`` (``<record id>#<inc>``,
   ``INCREMENT_RE``), ``serving_session`` (the started entry naming a session)
   and ``carrier_problems``, the one judgement of whether an entry or an open
   backlog item carries a remainder, which ``session brief`` and the gate both
   ask.

   Since ADR-027 increment 7 (ruling 22, :need:`DEC_ADR_027_D63` to
   :need:`DEC_ADR_027_D67`, :need:`DEC_ADR_027_D70`): an entry's
   ``waits_on``; the pure judgement of what an entry waits on, ``waits`` (a
   ``Wait`` value per dependency: ``met``, ``pending`` or ``never`` and why,
   following a failed entry to its retry and a partial landing to its
   carriers) and ``waiting`` (every queued entry's unmet ones), over the
   work items' standing it is handed; ``item_standings`` (``delivered``,
   ``open``, ``closed``, from each machine's ``delivered`` role or
   ``oracle.chain.delivered_states``); ``expand_waits`` (ranges such as
   ``Q215-Q219``), the cycle check and ``waiters``; ``carried_reason`` and
   ``carriers_of``, the one form of a done entry's carriers; and the plan
   page's "Waits on" cell.

   Since ADR-027 ruling 25 (BUG_194, :need:`DEC_ADR_027_D79`,
   :need:`DEC_ADR_027_D80`) and ADR-038 ruling 14 (BUG_195,
   :need:`DEC_ADR_038_D12`): the dependency graph as values, ``Link`` (a
   wait, a carried-by link or a retry) and ``Loop`` (one cycle's links, worded
   "Q1 → Q2 carried by Q3 → Q1"), a loop holding only with two or more waits
   in it; ``loop_through``, the loop a write would close through one entry
   (replacing ``cycle``), ``loops``, every loop standing now, ``held_by``, the
   loop an entry is in or waits into, and ``drop_command``, the ``queue
   wait-on`` that drops the suggested wait; ``needs_of``, the queued entries a
   waiting entry's unmet waits need that wait on nothing, and the outside
   work it met; ``carrier_problems`` refusing a carrier that would close a
   loop.

   Since ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D77`):
   ``live_retry``, the newest queued or started retry of a failed entry's
   work minted after it, the one answer ``queue remove --retry-of`` and
   ``queue add --retry-of`` ask, beside the retry a wait follows.

   Since ADR-035 increment 2 (:need:`DEC_ADR_035_I2`): whether the queue is
   in an in-repo project's data store (``in_data_store``) and whether it is
   on this machine (``unavailable``); ``queue_path`` refuses an unavailable
   queue (``QueueUnavailable``, exit 2, naming the link command) rather than
   fall back to the repository's ``paths.queue`` (:need:`DEC_ADR_035_D12`);
   ``editing`` takes a resolver and asks it once the lock is held
   (:need:`DEC_ADR_035_D7`); ``plan_page``'s data-store case, ``plan.rst``
   beside the queue file, no docs project asked (:need:`DEC_ADR_035_D8`).

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_I1`): an entry's
   ``resumes``, the session a continuation entry resumes (D5); ``triage_of``
   and ``retry_of`` are read on old entries and no longer written by the
   chain.

   Since ADR-037 increment 7 (IDEA_087, :need:`DEC_ADR_037_D23` to
   :need:`DEC_ADR_037_D26`): an entry's ``model`` (one word, refused at
   read when it is no text) and ``signed`` (``{by, request, record}``, read
   as written); ``Queue.add`` takes both; ``session_entry``, the newest
   entry that started or continued a session; ``ENTRY_COMMANDS`` and
   ``signature_problem``, why an entry's record does not hold its model at
   the launch (unread, carried by another entry, for another project,
   command, ref, brief, model, entry or session, or not verifying through
   the ``verify`` it is handed), or ``None``; the plan page's status cell
   names the model and whether it is signed.

   Since BUG_196 (:need:`DEC_ADR_038_D16`): ``Queue.requeue`` (an entry
   ``queued`` again with no session, where it stands or at a position) and
   ``Queue.after_reproduce`` (a reproduce-first verdict's edit), pure as
   ``mark`` is, which ``domains/queue`` makes under the lock and the
   hand-over's projection makes in memory.

   **Never does:** Decide which ``ref`` may go on it or vet a ``brief``
   (``domains/queue`` does); write a clock time; decide what runs next;
   write the plan page, read the docs project's needs or a session
   (``domains/queue`` does); commit anything

.. comp:: ``core/conformance``
   :id: COMP_CORE_CONFORMANCE

   **Owns:** The conformance scenario model (``Scenario``, ``Step``, ``Expected``) and
   where the shipped scenarios live (``data/conformance/``). Loading a scenario
   and refusing it whole: an unknown key, an unknown step kind, a known answer
   that names an unregistered rule (a refusal may also name a verdict
   predicate, ``core/verdicts.PREDICATES``), or a ``verdicts`` expectation on a
   step that does not show the verdicts or naming an answer that is not a
   standing. Reducing a replay's ``--json`` documents to an ``Outcome`` (a
   status per rule per destination; the rules, and a refused verdict
   submission's predicates, each refusal named; and each judgement guideline's
   answer per step that showed the verdicts). Comparing an outcome with a known
   answer, or with another replay's outcome, and rendering the divergence
   (ADR-012 D11)

   **Never does:** Evaluate a rule or a verdict, or run anything. The replay
   that drives the CLI is ``cli/conformance``'s. Read prose

.. comp:: ``core/guidelines``
   :id: COMP_CORE_GUIDELINES

   **Owns:** The project's guidelines ruleset (ADR-012 D3): schema versions 1, 2
   and 3 (ADR-032 D2, increment 1a; ADR-033 D1, increment 1); a ``ruled``
   entry's optional fourth key, ``signed`` (``Ruling.signed``, read and
   written, :need:`DEC_ADR_037_D4`); the plugins
   block's model, validation and rendering and its semantic-version ranges
   (``PluginMap`` and its parts, ``SemVer``, ``SemverRange``,
   :need:`DEC_ADR_033_I1`), the block in the defaults merge, ``stamp_origins``
   and ``default_standings``; the import rules derived from a filled plugins
   map (:need:`DEC_ADR_033_I2`: ``plugins.host-imports-entry-only``,
   ``plugins.composition-root-entry-only`` and ``plugins.<id>.imports-declared``,
   each carrying a ``PluginRule`` that names what it was derived for, on the
   block's evidence: ``imports``, ``fitness`` with the block's ``test``, or
   judgement), the project's source globs and the tree's files the load is
   handed for them (a globbed composition root naming a plug-in's file is
   refused), the external plug-ins' import names (``import``, ruling 26,
   compared through ``package_key``), and the boundary lists' version-3
   ``except``; the structure rules derived from the same map
   (:need:`DEC_ADR_033_I3`: ``plugins.<id>.entry``, ``plugins.<id>.kit-<part>``,
   ``plugins.presence-registry``, ``plugins.tier-registry`` and
   ``plugins.<id>.namespace-<kind>``), the version-3 check kinds ``exists``
   and ``listed`` they use, a pattern check's derived-only ``key_prefix``,
   and ``anchored``, where a tree kind's finding sits; the removal proof
   (:need:`DEC_ADR_033_I4`): ``RemovalRun``, one run of the removal test (a
   mode, a plug-in, a build profile and its filled selector), the template
   filled per run (``fill_removal``), the whole matrix the map names
   (``removal_matrix``: each plug-in's ``absent`` and, unless essential,
   ``locked`` and, where another plug-in requires it, ``resolved``,
   ``empty``, every build profile with the implied ``all`` and
   ``none``), the runs a change owes (``removal_owed``, ``RemovalOwed``: the
   touched plug-ins and their transitive dependants, ``empty`` for touched
   host code, the SDK surface or the composition root, the edited profiles,
   ``edited_profiles`` against the base's map), the derived
   ``plugins.<id>.removal-test`` rule on the derived-only tree kind
   ``declared``, and the removal contract the rules page states (D15);
   a map entry's ``extends`` and a build profile's ``resolves``
   (:need:`DEC_ADR_033_D26`, :need:`DEC_ADR_033_D27`,
   :need:`DEC_ADR_033_I9`), the profile checks over them, the cascade
   through ``requires`` and ``extends`` together (``dependants_of``,
   ``extenders_of``) and the ``resolved`` removal run of each plug-in
   another requires (``is_required``, :need:`DEC_ADR_033_D28`); the
   user's rulings on the map and the SDK's rules (:need:`DEC_ADR_033_I5`):
   ``set_plugin_ruling``, the line edit that writes a map entry's
   ``essential`` or ``approved``, the block read by ``unruled_changes`` (an
   essential, an approval or a ``kit_skip`` part added without its own new
   ``ruled``, and an ``owner: user`` block narrowed without the block's),
   and the derived ``plugins.<id>.sdk-range`` and ``plugins.<id>.approved``
   (derived-only tree kinds ``ranged`` and ``approved``),
   ``plugins.sdk-semver`` (the derived-only kind ``semver`` over the compat
   test, or judgement without one) and ``plugins.flags-only-narrow``
   (judgement, where the flag port is named); the model
   (``Ruleset``, ``Section``, ``Guideline``, ``Check``, exceptions and
   amendments; in version 2 ``LayerMap`` and ``Layer``, ``Ruling``, ``Origin``,
   ``Catalogue`` and ``Pattern``), the layer map's validation and the direction
   rules derived from it (``layers.<id>-depends-inward``), the load notes
   (``Ruleset.notes``: a layer that maps no files), the ``owner``, ``ruled``
   and ``origin`` keys with D7's two load-time refusals, ``origin_digest`` and
   ``stamp_origins`` (a default rule's ``origin`` digest), the defaults
   merge (``merge_defaults``, ``DefaultsMerged``, ADR-032 increment 1b):
   a project's ruleset text with the default set's absent sections, rules,
   layer block (its ``paths`` filled from a given map) and ``catalogue``
   key appended and its version raised, every byte the project wrote kept,
   the added origins stamped, and the result refused unless it reads back
   as exactly the project's ruleset plus those additions, and the plugins
   block it adds filled from a given fill of the keys the defaults write
   empty, the map as block entries, its origin the shipped block's digest
   (``plugins``, ``DefaultsMerged.filled``, :need:`DEC_ADR_033_I7`); ADR-032
   increment 2's ruleset edits, each a line edit that keeps every other
   byte and is refused unless it reads back as the ruleset meant
   (``add_exception`` on a rule or a layer, ``lower_severity`` with its
   ``ruled``, to ``warn`` or ``off``, ``retire_rule`` into ``retired``,
   ``replace_default`` of an updatable copy, ``RulesetEdit``; since
   ADR-043 increment 1, ``add_rules``, a project's own sections and rules
   appended as written, each rule with its ``ruled``, refused on an id the
   ruleset holds or a key the ruling writes, :need:`DEC_ADR_043_I1`); ADR-032 ruling
   13's paused rules (``severity: off``, held in ``Ruleset.paused``, which
   ``by_id`` skips and ``any_rule`` finds) and retired ones
   (``Ruleset.retired``, ``Retired``), a retired id held by the merge so it
   is never added back,
   the default set filled for a project with no ruleset (``fill_defaults``),
   each default's standing against the project's copy (``default_standings``,
   ``DefaultStanding``: current, updatable, diverged), and the changes to an
   ``owner: user`` rule or map no new ruling covers (``unruled_changes``),
   :need:`DEC_ADR_032_I2`; every ruling a ruleset holds, by where it sits
   (``rulings_in``), and whether a signed plan's ``entry`` holds a given
   ruling (``plan_holds_ruling``), :need:`DEC_ADR_037_I2`; the pattern
   catalogue's schema and validation and its page (``render_patterns``,
   ``PATTERNS_PAGE``), and ``covers`` (under ``applies_to``, outside
   ``exclude``); the validation that collects every problem and refuses the
   ruleset whole, the sub-schemas of all five check kinds and which engines
   this build accepts (``imports``, which needs an adapter, and ``fitness``,
   which needs none, with the layer map's ``evidence: fitness`` and its
   ``test``, ADR-032 increment 5), reading and validating the registry files a ``cochange``
   rule names (``Registry``), and the content hash (``digest_of``, twelve hex);
   the generated checklist's text in each ``docs.format``
   (``render_checklist``), its managed marker and reading one back
   (``split_managed``), a text under that marker for another page's renderer
   (``managed_text``) and how a file on disk stands against a fresh
   rendering (``managed_state``: new, current, stale, edited or unmanaged;
   the plan page's, ADR-032 increment 6); the rules as needs (ADR-018 D12, increment 4:
   ``render_rule_needs``, ``rule_need_id``, ``RULES_PAGE``), each rule one need
   of a given directive and prefix, its need-id links and amendments as
   ``decided_by``, both pages rendered from no ruleset too, as the docs starter
   writes them, and two rule ids that give one need id refused at load; the
   managed instruction-file block (``render_index_block``) and the oversight
   paragraph it carries after its header (``OVERSIGHT``, whose verdicts line
   is ``OVERSIGHT_ON_SUBMIT``, the one place its words live,
   :need:`DEC_ADR_040_D2`; the verdicts line's judged sentence
   ``OVERSIGHT_JUDGED``, and ``oversight(judged)``, the paragraph with or
   without it, :need:`DEC_ADR_040_I2`; the sentence that ends the verdicts
   line in every project, ``OVERSIGHT_OVERTURN``, :need:`DEC_ADR_040_I4`), its begin/end
   markers, finding the pairs and refusing a malformed one by line
   (``find_blocks``, ``BlockError``), the three-way state (``block_state``),
   and rewriting or appending one (``replace_block``, ``append_block``); the
   ratchet baseline's format (``BaselineEntry``, ``parse_baseline``,
   ``render_baseline``, and ``baseline_rule_problems`` against a ruleset,
   through ``baselined``: a pattern, ``exists``, ``listed`` or ``imports``
   boundary rule, never a ``fitness`` one, whose test keeps its own ratchet),
   refused whole by line (``BaselineError``); what a rule's findings depend on,
   compared structurally between two copies of it (``definition_of``, DN-6);
   ``parse`` takes a ``read`` callable for a ruleset read as a revision held
   it; the one reading of whether a file brings a rule into play (``matches``,
   ``path_exception``, ``meets``, A4's DN-3, moved here in A5 increment 1);
   phase-scoped selection (ADR-012 D7, A5 increment 1): the state roles each
   rule phase reaches (``ROLE_PHASES``, ``BUILD_PHASES``, ``phases_for``:
   design and always for a design state and for a state carrying none of the
   selection's roles, review, landing and always for a review state, nothing
   for a landing or abandon state, the union over several roles),
   ``select(ruleset, roles, paths)``, pure, filtering by ``meets`` with empty
   paths meaning no file filter, and ``render_selected``, the selected rules'
   full text through the checklist's own per-rule writer; the injected texts'
   plain data and pure renderers (the A5 ruling D8): the turn index
   (``TurnIndex``, ``render_turn_index``, A5.2) and what an edit carries
   (``AdvisedFinding``, ``EditAdvisory``, ``EditGuidelines``,
   ``render_advisory``, moved down from the host, and ``render_edit``, the
   findings then the statements under one cap, A5.3)

   Since ADR-037 increment 5: ``TurnIndex.pin_refused`` and
   ``pin_problem``, and ``render_turn_index``'s pin line naming only the
   rules a verdict is refused on (:need:`DEC_ADR_037_D16`)

   Since ADR-040 increment 2 (:need:`DEC_ADR_040_D7`,
   :need:`DEC_ADR_040_I2`): a rule's kind of fix, ``fix: design | local``
   (``FIX_KINDS``), optional in version 2 and 3 and refused naming both
   values; ``Guideline.fix`` as declared and ``Guideline.fix_kind``, the
   family default where none is (``DESIGN_FAMILIES``: ``layers``,
   ``solid``, ``patterns``, ``docs`` and ``plugins`` are design, every other
   family local), printed by the rule writer as ``- Fix:``; a ``design``
   fix made ``local`` on an ``owner: user`` rule read as a loosening by
   ``unruled_changes``; and the ``judge`` state role among
   ``ROLE_PHASES``, seeing what ``review`` sees

   Since ADR-041 increment 6 (:need:`DEC_ADR_041_D7`,
   :need:`DEC_ADR_041_I6`): the ``pattern`` kind's ``markers`` engine
   (``MARKERS``), a check's keys read by its engine (``regex``: ``in`` and
   ``match``; ``markers``: ``markers``, a list from ``MARKER_KINDS``,
   ``suppression``, ``coverage_ignore`` and ``update_goldens``), refused
   where no configured adapter offers ``markers``, never baselined
   (``baselined``) and never advised at an edit; the engine seam the user
   ruled on 2026-12-15 (:need:`DEC_ADR_041_I6`): ``Engine``, one engine of
   a ``pattern`` or ``boundary`` check as a strategy
   (``patterns.rst#gof.strategy``) carrying its keys, its ``read``, the
   adapter question it ``needs`` and its ``unoffered`` refusal, its
   ``summary``, ``unbaselined`` and ``advised_at_edit``; ``ENGINES``, the
   table of them (``regex``, ``markers``, ``imports``, ``fitness``; a table
   is data, so no catalogue pattern), ``engine_of`` and ``engines_of``.
   The reader's ``engine_check``, ``_check_summary``, ``baselined`` and
   ``baseline_rule_problems`` ask the descriptor and branch on no engine's
   name, so a new engine is one entry in that table.

   **Never does:** Import ``core/rules`` (the registered ids are a parameter);
   evaluate a check; write a file (``domains/guidelines`` does), or decide
   where one goes (``core/rules``' render plan does); decide where the ruleset
   lives (the manifest says, and ``core/rules`` reads it)

.. comp:: ``core/findings``
   :id: COMP_CORE_FINDINGS

   **Owns:** The mechanical guidelines' evaluation (ADR-012 D4, A3 increments 3 and 4):
   ``Finding``, its record in D5's shape, ``fingerprint`` (twelve hex of
   SHA-256 over the rule id and a kind-specific key, shared with the ruleset's
   exceptions), the ``pattern``, ``boundary`` and ``cochange`` evaluators over
   the changed files, a ``fitness`` boundary answered from its test's latest
   run over the tree in hand (``fitness_answer``, ``FitnessAnswer``, the
   ``Fitness`` callable, ADR-032 increment 5), an ``each`` template's derived
   path (``derive``), with
   path and fingerprint exceptions named and unanswerable files counted as
   findings; the ratchet's arithmetic (``ratchet``, ``Stale``, ``counted``, A3
   increment 5) over the entries ``core/rules`` read; the only-shrinks
   arithmetic (``growth``, ``Growth``, A3 increment 6) between the base
   branch's entries and the change's, through the change's renames; a judgement
   rule's mechanical N/A conditions (``na_answer``, ``NaAnswer``, A4 increment
   2), ``no_added_match`` and ``no_executable_change`` over the rule's files,
   read through ``core/guidelines``' ``meets`` (A4's DN-3); for a rule derived
   from the layer map (ADR-032 D2), a reference crosses when its target lies
   in an outer layer (its ``paths`` minus its ``exclude``), and a file the map
   places in two layers is one unanswerable finding naming both, whose fix is
   an ``exclude``; a boundary list's ``except`` taken back out of it, and an
   external reference judged only by the check's ``packages``; for a rule
   derived from the plugins map (ADR-033, :need:`DEC_ADR_033_I2`), whether a
   target crosses is decided through the map by one function per derived
   rule, and a source file two plug-ins hold is one unanswerable finding
   naming both; the tree kinds ``exists`` and ``listed``
   (:need:`DEC_ADR_033_I3`), each asked once per rule when the change touches
   a file it covers, ``exists`` over the tree's file list and ``listed`` over
   its file's ids, every finding fingerprinted; a pattern's ``key_prefix``,
   a namespace key that does not start with its plug-in's id; the
   derived-only tree kind ``declared`` (:need:`DEC_ADR_033_I4`), one
   fingerprinted finding at its anchor where the map names no removal-test
   selector; the derived-only kinds of :need:`DEC_ADR_033_I5`: ``ranged``
   (a plug-in's sdk range missing or excluding the SDK version) and
   ``approved`` (an external plug-in's capabilities the user did not
   approve), each asked once at its anchor, and ``semver``, the SDK's
   compat test answered as a fitness test is and, on a red run, the base's
   version asked of the injected ``SdkBase`` (``BaseVersion``): clean when
   the major version rose; and ``touches``, a baseline entry's path (a file, or the folder an ``exists``
   finding sits at) touched by the change; the ``markers`` engine
   (ADR-041 D7, :need:`DEC_ADR_041_I6`, ``patterns.rst#domain.specification``):
   a changed file's markers, through the injected ``Markers`` callable,
   counted per kind and name in the tree and at the merge base through
   ``History``, each rise a finding on the line of a marker new by
   fingerprint (rule, kind, name and line), a file the injected
   ``SetAside`` callable names set aside and named, and either side
   unreadable an unanswerable finding. ``MarkerLike`` is the structural view
   of the adapter's ``Marker`` value object (``patterns.rst#domain.value-object``),
   ``Markers`` a port ``core/rules`` adapts the adapters to
   (``patterns.rst#gof.adapter``) and ``SetAside`` a predicate naming its
   reason (``patterns.rst#domain.specification``), both injected
   (``patterns.rst#enterprise.dependency-injection``). Since the engine
   seam (:need:`DEC_ADR_041_I6`), ``evaluate`` dispatches through tables
   beside ``_TREE_EVALUATORS``, keyed by the rule's strategy (its engine's
   name for ``pattern`` and ``boundary``, else its kind):
   ``_FILE_EVALUATORS`` per changed file (``regex``, ``markers``,
   ``imports``, ``cochange``) and ``_TEST_EVALUATORS`` once over the files
   a rule covers from a recorded run (``fitness``, ``semver``), each naming
   the inputs it needs; each entry a strategy (``patterns.rst#gof.strategy``)
   over one shared ``_Inputs``, so no engine's name is branched on

   **Never does:** Read a file, list the tree, call ``git``, or ask an adapter
   directly: the bytes, the file list, the mask, the references and the
   change's history (``History``) arrive as callables. Give a cochange finding a fingerprint (DN-4). Decide a
   gate's verdict or level (``core/rules`` does). Persist a finding (DN-16)

.. comp:: ``core/verdicts``
   :id: COMP_CORE_VERDICTS

   **Owns:** The judgement verdict (ADR-012 D5, A4 increment 1, DN-1): ``VerdictRecord``
   and ``Citation``, the record ``evidence["verdicts"]`` holds (rule, status,
   citations with each file's blob, tests, na condition, note, ruleset, state,
   surface; no clock time; ``agent``, the acting agent the host stamps, and
   ``token``, the submission's, each written only when set and both dropped by
   ``resubmitted``, A4 increment 8); a submission read into ``Submitted`` and
   ``Cited`` with every shape problem named (``parse_entry``,
   ``parse_submission``); one pure check per D5 predicate, P1 to P7, each
   answering ``Problem``\ s with the predicate and the fix, P5 accepting an
   ``na`` on a mechanical condition only when the engine's ``NaAnswer`` holds
   (A4 increment 2); ``check`` over one entry and ``check_all`` over a
   submission, one rule answered twice refused; each refused line as a
   ``Refusal`` naming its predicate, entry and rule apart from the prose, and
   ``PREDICATES``, every name a refusal gives (A4 increment 7); P5's
   refusal of any ``na`` on an ``owner: user`` rule (ADR-032 D7, increment
   2); for
   ``guidelines.verdicts_complete`` (A4 increment 3), the owed rules (``owed``,
   over ``not_owed``, the one reading of why a rule is or is not owed), a
   record read back as a submission (``resubmitted``) and each owed rule's
   ``Standing`` (``standings``: current, missing, stale, or answered by the
   engine's N/A, a pass or fail on it set aside); for ``guidelines verdicts
   show`` (A4 increment 4), the recorded verdicts on rules no longer owed
   (``unowed``); the state roles a verdict is accepted in
   (``ACCEPTING_ROLES``: ``review`` and ``judge``, DN-2 widened by
   :need:`DEC_ADR_040_D6`), asked of the state and never of who submitted

   Since ADR-037 increment 5: ``judged_alike`` (a rule's statement,
   applies_to with exclude, and check), ``pinned_judgement``, the one
   judgement of the digest a verdict is judged against, which
   ``judged_against`` and ``refused_on_pin`` (the rule ids a verdict is
   refused on, for the turn hook) both ask (:need:`DEC_ADR_037_D16`); and
   ``signed`` on a ``VerdictRecord``, an engine-only key ``resubmitted``
   drops (:need:`DEC_ADR_037_D17`)

   Since ADR-040 increment 4 (:need:`DEC_ADR_040_I4`): the user's overturn.
   ``overturned``, the engine-only key of the user's fail (the status it
   overturned); ``overturnable``, the latest record on a rule and why it
   may not be overturned; ``overturn_record``, the user's fail built from
   it; the ``overturned`` standing (``OVERTURNED``), a failure at any
   severity read without the re-check and set aside by no engine N/A,
   which ``_standing_of`` builds carrying its behaviour as data:
   ``holds_any_severity`` and its own ``fix`` line, so the gates that read
   a ``Standing`` never test its kind; since BUG_203
   (:need:`DEC_ADR_040_B203`) ``refuses_grant`` beside them, why a grant not
   given over the overturn passes it nothing, ``change`` on a
   ``VerdictRecord`` and on the user's fail, an engine-only key, and
   ``overturn_in_force``, the one reading of whether the overturn stands on
   a rule, which the standing and P7 both ask through ``Facts``, answering an
   ``Overturn`` with its note, its name, the changes overturned and its fix
   line; and
   the follow-up's title, body and brief (``followup_title``,
   ``followup_body``, ``followup_brief``)

   **Never does:** Read a file, call ``git``, read the clock or scan for
   privacy itself: the bytes, the added lines, the test runs, the pin, the scan
   and the engine's answer to a mechanical N/A condition arrive as ``Facts``.
   Evaluate an N/A condition itself (``core/findings`` does). Record a verdict
   (``domains/pipeline`` does). Read the note or the agent to decide anything
   (D5 item 6, D1 item 2)

.. comp:: ``core/agents``
   :id: COMP_CORE_AGENTS

   **Owns:** The host-neutral agent source (ADR-012 D8, A6 increment 2): the model
   (``AgentSource``, ``Section``), the frontmatter of ``name``, ``description``
   and ``capabilities`` (read, edit, shell, dispatch), the whole-line section
   anchors an overlay targets, and ``parse``, which refuses a source whole
   naming every problem (``AgentSourceError``); ``model``, ``tools`` and
   ``roles`` refused by name. The tier vocabulary (``TIERS``, A7 increment 1,
   ADR-012 D9): ``light``, ``standard`` and ``deep``, read as the optional
   frontmatter ``tier`` and refused naming the three; ``effort`` refused by
   name beside ``model``, in a source and in an overlay
   (:need:`DEC_ADR_039_D1`). The overlay (A6 increment
   3): ``merge`` applies a versioned YAML overlay's ``append``,
   ``insert_after``, ``replace`` and ``description_append`` operations in
   order, and refuses it whole, each problem with its fix (``OverlayError``,
   ``OverlayProblem``); ``tier`` in an overlay is refused, naming
   ``agents.tiers`` as the route

   **Never does:** Rank or compare tiers; know a host or its tool names; read a
   file (the caller hands it the text, the overlay's too); render a host's file
   (that is ``hosts/``); decide where an overlay may live or scan it for
   privacy (the host's plan does)

.. comp:: ``core/docformat``
   :id: COMP_CORE_DOCFORMAT

   **Owns:** One reader per ``docs.format`` (ADR-016 D1, ruling 5): the file suffixes a
   doc carries, its headings and its links with their 1-based lines, fenced
   code skipped. Markdown in increment 1 (ATX and setext headings, inline and
   reference links, code spans skipped); reStructuredText as ``sphinx``
   (``RstReader``, ADR-018 increment 2): section titles under an underline, or
   between an overline and a matching underline, starting in the first column
   after a blank line unless an overline insets them, an adornment shorter than
   its title kept from four characters, as docutils keeps it; links from
   ``:doc:`` and ``toctree`` entries (``Link.document``: a document name
   without its suffix), ``:download:``, the ``include``, ``literalinclude``,
   ``image`` and ``figure`` arguments, embedded hyperlink targets and target
   definitions, ``:ref:`` read as the label it is, not a file; literal blocks,
   code directives (``code-block``, ``mermaid``, ``math`` and their kin),
   doctest blocks, inline literals and comments skipped; ``reader_for`` answers
   ``None`` for a format without one; ``normalise_heading``, whitespace
   collapsed and case folded; ``rst_directives`` (ADR-018 increment 4), each
   rST directive's name, argument, options and content, for the element needs;
   ``detect_format`` (increment 4), the format most of a set of file names
   carry, ``.rst`` as ``sphinx``, a tie to the name sorting first, for ``docs
   adopt``

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D20`): ``rst_increments``,
   the rows of a page's ``Increments`` section, read from its grid table or
   ``list-table`` (``Increment``: the first cell's id, the row's text, whether
   it is marked built or dropped and the ruling it cites). Since BUG_177
   (:need:`DEC_ADR_031_B177`): whether the row is ruled out, its id not an
   increment number (``Later``, ``Fast follow``) and its text citing a
   ruling.

   **Never does:** Read a file; decide what a gap is (``domains/docs`` does)

.. comp:: ``core/needs``
   :id: COMP_CORE_NEEDS

   **Owns:** The docs project's needs (ADR-018 increment 3): the seven roles and their
   default types, the item types' prefixes following ``items.id_prefix``
   (``default_types``, ``types_of``, ``type_of_role``); what a need id is
   (``NEED_ID``, ``is_need_id``) and the part after its prefix (``id_stem``,
   increment 4); the load check of ``docs.needs.types`` and
   ``docs.needs.require_links`` that ``core/manifest`` calls
   (``type_problems``, ``link_rule_problems``); the docs project's source
   directory (``resolve_srcdir``, ``srcdir_of``, against a session's tree when
   asked, and against the store's main checkout whatever is asked when the docs
   are kept in a store, ``docs_store_root``: ``docs.needs.srcdir``, or its default rule, ``default_srcdir``, the
   nearest ``conf.py`` at or above ``paths.docs`` strictly below the root,
   moved here from the ``sphinx`` adapter by ADR-020 D8); a built ``needs.json`` read (``parse_needs_json``,
   ``load_needs_json``: sphinx-needs 8.x and 9.x write ``versions``, the
   current version, ``needs``; link options from ``needs_schema``'s
   ``field_type: links``, or the keys with a ``_back`` twin), each need's file
   and line; the check against the types, the required-link rules and
   ``docs.needs.decision_statuses`` (``check``, ``Problem``), an external need
   held to nothing and a role with no needs no failure, each problem tagged
   with the setting that settles it (``SETTINGS``), counted by it
   (``by_setting``), sampled in turn from each kind (``sample``) and turned
   into one fix line per kind naming the setting and what the needs carry
   (``advise``, BUG_128); counts by role and type
   (``classify``); the strict build's record (``BuildRecord``,
   ``record_relpath``, ``read_record``) keyed by the source tree's digest
   (``tree_digest``: every file's path and bytes, hidden directories and
   ``_build`` left out), and the last one recorded that kept a ``needs.json``
   (``latest_record``, increment 5); for D8 and D9 (increment 5), the default
   refused homes (``DEFAULT_REFUSED_PATHS``), the prefixes of a set of roles'
   types (``prefixes_of``) and the need ids a text cites with one, whole tokens
   only (``cited_ids``); the directives of a set of roles' types
   (``directives_of``, ADR-032 increment 3), by which a page holding a
   decision need is told

   **Never does:** Run a build or any command; parse rST; write the record
   (``domains/docs`` does)

.. comp:: ``core/mdconvert``
   :id: COMP_CORE_MDCONVERT

   **Owns:** Markdown converted to reStructuredText (ADR-018 D14, increment 6) through
   pandoc's JSON tree, pandoc handed in as a callable (``Pandoc``): the tree
   read (``-t json``), rewritten, and written (``-f json -t rst``); a link
   mapped by the caller's ``link(url)`` (``Target``) to ``:need:`` or
   ``:doc:``, kept, or refused; raw HTML and a refused link leaving the
   smallest block holding it as ``.. invariant-unconverted::``
   (``UNCONVERTED``) with its Markdown, an HTML comment kept as an rST comment,
   ``mermaid`` and ``plantuml`` blocks as their directives, section ids
   dropped; a prose page (``convert_prose``; with ``nested``, text standing
   inside a directive, as an item body does, its headings rubrics and a
   horizontal rule left unconverted, ruling 20) and a decision record
   (``convert_adr``): the record need holding the metadata, its status and
   ``amends``/``supersedes`` read from it, each ``D<k>`` heading a need
   ``part_of`` it, deeper headings rubrics, each ruling under its
   ``adr-<nnn>-ruling-<k>`` label (``Converted``)

   **Never does:** Run pandoc, read or write a file, decide what a link names
   (the caller's ``link`` does), or invent an element need

.. comp:: ``core/sweep``
   :id: COMP_CORE_SWEEP

   **Owns:** The sweep record (version 1) and its file name; the short hash every
   persisted hash is written as, and the prefix match a reader compares a
   recorded head by (BUG_090); where the records live (``directory_of``) and
   the cadence and grace (``cadence_of``); reading committed records from a git
   ref, and the last one on a branch (``last_on``); the finding keys; the diff
   against the last sweep (new, still broken, recovered, floor drops); settling
   new reds by their re-runs (flaky, the cap of 20); the dedup against open
   items; a record's age and whether it is overdue (ADR-010); the record's
   additive ``removal`` matrix and its ``removal:<key>`` finding keys, a
   matrix red unbaselined where the last sweep recorded no matrix
   (:need:`DEC_ADR_033_I4`); the record's additive ``builds``, the target
   matrix's legs and their outcomes (``LEGS``, ``BUILD_OUTCOMES``), a leg's
   outcome from its exit, its ``owed_exit`` and whether its reading trusts
   it (``leg_outcome``), its ``build:<target>`` and ``integration:<target>``
   keys (``leg_key``, ``leg_reds``), the legs a sweep did not judge
   (``leg_unjudged``: owed or unfilled, neither still broken nor recovered),
   and each owed leg's run read back through the committed records
   (``owed_legs``, an ``OwedLeg``: since when, and the date it last passed)
   (:need:`DEC_ADR_041_I3`)

   **Never does:** Run anything; file or commit anything; decide which file the
   floor holds (that is ``core/rules``' ``sweep_below_floor``)

.. comp:: ``core/questionnaire``
   :id: COMP_CORE_QUESTIONNAIRE

   **Owns:** The configuration questionnaire (ADR-017 D1, D2, increment 1): the shipped
   catalogue (``data/questionnaire/catalogue.yaml``) and its check at load
   (``load_catalogue``, ``Catalogue``, ``Entry``, ``Section``); each question
   resolved against a project (``resolve``, ``Question``): its default and
   provenance as ``config show`` reads them, its current value at the target
   level, the levels allowed to hold its key (``allowed_levels``, ``targets``,
   ``default_target``) and its choices; the commands and docs steps expanded
   into the questions they ask, and the home step into ``home:location``
   (ADR-020 D4: ``HOMES``, ``HOME_DESCRIPTIONS``, ``home_question``,
   ``home_of``, the report's first row); the non-interactive ``init`` report
   (``core_report``, ``render_report``, D9); judging an answer (increment 2):
   its kind read (``parse_answer``, ``Refused``), its choices, path rule and
   command shape checked (``command_problem``, ``command_problems``, the one
   shape check ``doctor`` reads, ruling 13) and the configuration it produces
   validated through a ``Draft`` of the levels; the nearest level that may hold
   an answer (``route``, D4); the write plan, changed answers only, the
   inherited value removing a key (``plan``, ``Answer``, ``LevelWrite``,
   ``WritePlan``, D5, ruling 12); scripted input and the questions as data
   (increment 3, :need:`DEC_ADR_017_I3`): ``--set`` and the ``--answers``
   file read (``parse_set``, ``read_answers``), ids mapped to answers with an
   unknown id refused naming the nearest (``scripted``, ``Scripted``), and
   the ``--questions`` document (``questions_document``); since increment 4
   (:need:`DEC_ADR_017_I4`) the levels' ``questionnaire`` block applied over
   the shipped catalogue and every refusal of it, the one function
   ``Manifest.validate`` calls at load (``catalogue``, ``overridden``,
   ``UNASKED_KEYS``: no question over ``docs.format``, ADR-018 D11), the
   record locations a project's home offers (``offered_locations``), the
   review's rows (``placed``, ``Placed``), an answer moved between levels and
   judged again (``Draft.restored``, ``Draft.moved``) and the one-store check
   of a scripted ``store:location`` (``STORE_LOCATION``, ``step_answer``,
   ``store_location_problem``)

   **Never does:** Prompt for anything; write any level; run a command; import
   above ``core``

.. comp:: ``core/machines``
   :id: COMP_CORE_MACHINES

   **Owns:** locating and assembling the state machines: the shipped ones under
   ``data/machines`` and a project's own (``methodology.extra_machines``), a
   project machine shadowing a shipped one of the same id; the docs-first gates
   injected on every pipeline machine (``DOCS_FIRST_GATES``, ADR-018 D5;
   ``docs.ahead_of_code`` on the entry of every ``review``-role state,
   ADR-032 increment 3), the ``design`` role's name (``DESIGN_ROLE``), the
   ``build`` role's (``BUILD_ROLE``), a lane's build states
   (``build_states``: the states with that role, or with neither ``design``
   nor ``abandon`` where a machine names none) and the edge its build begins
   on (``begins_build``, the first into a build state, :need:`DEC_ADR_032_B169`),
   ``sweep.fresh`` beside each gate a sweep cadence moves, and, in a store
   project only, ``store.docs_lock_released`` on the exit of every state with
   the ``design`` role (``STORE_LOCK_GATES``, ADR-014 D5, increment 4c-1), so
   an in-repo project's machines are unchanged; a project's own steps, each
   ``step.<name>`` an entry gate of the state its point names: a
   ``pipeline.enter.<state>`` step on that state in every pipeline machine
   that has it, ``session.before_merge`` on ``merged`` and
   ``session.before_teardown`` on ``torn_down`` (ADR-021 D2, increment 1),
   and ``session.after_merge`` holding ``torn_down`` (D5, increment 2),
   none where no step is declared; the agent-role gates on the landing
   entry (``AGENT_ROLE_GATES``: the design gate where a ``design``-role state
   is, the review gate on every machine, and ``agents.judge_agent_ran``
   where a ``review``-role state is, the states a verdict is accepted in,
   :need:`DEC_ADR_040_I2`); the guidelines landing gates
   (``GUIDELINES_GATES``) on a project with a ruleset, the plug-in removal
   proof ``plugins.removal_proven`` among them (:need:`DEC_ADR_033_I4`);
   ``build.passes`` on the landing entry of every lane that lands code
   (``BUILD_GATES``, ``lands_code``: a landing carrying ``test.all_pass`` and
   a work state with none of the ``design``, ``review``, ``landing`` and
   ``abandon`` roles; :need:`DEC_ADR_041_I1`), and ``lint.clean`` beside it
   in the same lanes (``LINT_GATES``, :need:`DEC_ADR_041_I2`);
   and every state of every lane a pipeline
   may start in (``lane_states``), each with the lanes that have an edge
   into it and the lanes that start in it, what a ``pipeline.enter`` point
   is checked against at load; and which command each such lane's gates
   read a run of (``command_needs``, :need:`ADR-015 <DEC_ADR_015>` D2,
   increment 2): ``commands.test`` for a ``test.*`` gate,
   ``commands.coverage`` for ``coverage.meets_floor``, ``commands.build``
   for ``build.passes`` (ADR-041 D1) and ``commands.lint`` for
   ``lint.clean`` (ADR-041 D5), by lane and gate, a
   gate at level ``off`` or a floor of 0 requiring nothing. ``doctor``'s
   command rows read it, and judge the adapters' coverage themselves, since
   this module imports no adapter (``core/machines`` is not drawn, as for its
   other readers).

   **Never does:** import ``core/rules``: it names rule ids, and the registry
   resolves them.

.. comp:: ``core/builds``
   :id: COMP_CORE_BUILDS

   **Owns:** the per-change build (:need:`ADR-041 <DEC_ADR_041>` D1,
   :need:`DEC_ADR_041_I1`): which declared ecosystems a command is armed for
   (``arming``, one ``Arming`` value per ecosystem: its key, template,
   provenance and whether a configuration level set it, asked of
   ``core/manifest``; asked by command name, so the lint arms by it too), the
   reason nothing is armed, naming the command (``unarmed_reason``), whether a
   recorded run is over the tree in hand (``over_tree``), the
   ``build_runs`` record's one shape (``build_record``) and its one reading
   (``build_answer``, a ``BuildAnswer``: the latest run of an ecosystem over
   the tree in hand, ``pass``, ``fail`` or ``missing`` with a note), and the
   fix line it names (``BUILD_FIX``).

   **Never does:** run a command, read git or the pipeline record; the
   domain runs and records, the rule reads the evidence and signs the tree.

.. comp:: ``core/lints``
   :id: COMP_CORE_LINTS

   **Owns:** the per-change lint (:need:`ADR-041 <DEC_ADR_041>` D5,
   :need:`DEC_ADR_041_I2`): the ``lint_runs`` record's one shape
   (``lint_record``, the findings as plain ``{path, line, code, message}``
   mappings, an empty list beside a non-zero or missing exit recorded as
   null) and its one reading (``lint_answer``, a ``LintAnswer``: the latest
   run of an ecosystem over the tree in hand, ``pass``, ``fail`` or
   ``missing``, the findings that block because their file is touched and
   the ones only reported, or the exit status where none were read), and
   the fix line it names (``LINT_FIX``); a run's ``hazards``, its command's
   (:need:`DEC_ADR_041_I6`), which fail it as they fail a build.

   **Never does:** run a command, read a tool's output or import an
   adapter; the adapter reads the findings, the domain runs and records,
   the rule names the touched files and signs the tree.

.. comp:: ``core/steps``
   :id: COMP_CORE_STEPS

   **Owns:** a project's own steps, read (:need:`ADR-021 <DEC_ADR_021>`
   D1 to D4, increment 1): the declarations under ``steps`` (``declared``,
   ``Step``) and the refusals ``Manifest.validate`` asks of them
   (``validate``); the lifecycle points (``POINTS``) and the state each
   session point guards (``SESSION_STATES``) or, after the merge, holds
   (``HOLDS``, increment 2); which steps are due at a point
   (``due``, every one not ``off``); the tree a step runs in and its rule
   judges (``tree_of``: the session worktree, the main checkout for
   ``session.before_handoff`` and ``session.after_merge``); the record of
   runs and debts under the state root, ``steps.json`` (``runs``,
   ``last_run``, ``open_debts``, ``matching_run``, ``holding_run``, the
   run that decides an after-merge hold, and ``session_anchor``, the
   merged commit read from the session's own run when its branch is gone,
   :need:`DEC_ADR_021_B144`), and the debts summarised for a status line, a handoff
   note and the oracle (``debt_summary``, ``debts_line``)

   **Never does:** run a step's command or write the record
   (``domains/steps`` does); judge a step (``core/rules`` does)

.. comp:: ``core/rulings``
   :id: COMP_CORE_RULINGS

   **Owns:** what a configuration loosens and the rulings that allow it
   (:need:`ADR-021 <DEC_ADR_021>` D6 to D8, increment 3): the loosenings
   (``loosenings``, ``Loosening``, ``profile_loosens``, ``shadows``) judged on
   the configured levels against the shipped ``standard`` profile; the
   load's judgement (``judge``): a ruling's ``by``, ``date`` and ``reason``,
   a stale ruling, a ruling at the user level, and a loosening with no
   ruling refused once a level carries ``enforcement.rulings``
   (``in_force``), collected for one release before that (``unruled``,
   ``warning``) and while ``collecting``; where a ruling is written
   (``own_level``: the in-repo manifest, or the repository's block in the
   store's ``invariant.yaml``), what ``rules loosen`` and ``rules
   carry-over`` would write (``plan_loosen``, ``plan_carry_over``, ``Plan``),
   the comment above an entry as a carried-over reason (``comment_for``), the
   line edit that keeps every other line of the file and is refused unless
   it reads back as exactly the settings meant (``edit_text``), and the write
   that puts the file back when the configuration would not load
   (``write``); which files a config level is read from
   (``is_config_file``), and which rulings an edit adds or changes
   (``changed_rulings``); which ``ruled`` entries an edit of any YAML file
   adds or changes, each keyed by where it sits (``changed_ruled``, ADR-032
   increment 2); whether a file is the user config (``is_user_config``) and
   whether an edit changes its ``signing`` block (``changed_signing``),
   :need:`DEC_ADR_037_I2`

   **Never does:** ask for the confirmation (the CLI does, at a terminal);
   decide that an edit is refused (``core/rules`` does, from its answer)

.. comp:: ``core/signing``
   :id: COMP_CORE_SIGNING

   **Owns:** what a signed ruling is and how it is checked
   (:need:`DEC_ADR_037_D5`): ``Confirmation`` (the planned confirmation, its
   canonical JSON and its digest), ``challenge``, ``Signer``,
   ``SignedRecord``, the CBOR reader the authenticator's bytes need,
   ``read_registration`` (an attestation checked into a credential: the
   client data, the RP id hash, the flags, the COSE key) and
   ``verify_assertion`` (a WebAuthn assertion checked against a signer's
   key with ``cryptography``); ``read_record`` and ``verify_record``, a
   logged record re-verified on its own at the landing: its plan's digest,
   its signer's key, the assertion over the challenge
   (:need:`DEC_ADR_037_I2`); ``Registration``, a pending registration as a
   value: its approval plan, digest and challenge, its expiry, the signer
   it becomes (:need:`DEC_ADR_037_D12`); ``SigningRefused``, naming why

   Increment 5's verdict request (:need:`DEC_ADR_037_D17`: ``kept_digest``,
   a request's ``kind`` and ``challenge(kept)``, a record's ``kept`` and
   ``rejected``) was retired by ADR-040 increment 5 (:need:`DEC_ADR_040_I5`): every request
   is a ruling's, its challenge over the plan's digest

   Since increment 8 (:need:`DEC_ADR_037_D29`, :need:`DEC_ADR_037_D31`):
   ``Decline``, a ruling's request declined on the page as a value (when,
   and the user's note), and ``SigningDeclined``, the refusal that carries
   the request and the note, so a caller tells a decline from every other
   refusal

   **Never does:** read or write a file; ask anyone anything; implement a
   cryptographic primitive (``hashlib`` and ``cryptography`` do)

.. comp:: ``core/signingstore``
   :id: COMP_CORE_SIGNINGSTORE

   **Owns:** where signing state is kept (:need:`DEC_ADR_037_D8`):
   ``SigningHome``, a ``JsonStore`` over ``<invariant home>/signing/``,
   owner-only, holding the requests, their signatures, the pending
   registrations (each filed with the nonce its approval signs,
   :need:`DEC_ADR_037_D12`), the page's creation challenges (each issue
   dropping the expired ones, BUG_175) and the spent-nonce ledger
   (``spend_nonce``, ``nonce_spent``) under one lock; ``RulingLog``, the append-only ``signed-rulings.jsonl``
   beside the ruleset, its write admitted by an injected callable
   (:need:`DEC_ADR_037_D4`), and its read, ``RulingLog.records``: each
   record by its id, and how many lines did not read
   (:need:`DEC_ADR_037_I2`)

   Increment 5's verdict request (:need:`DEC_ADR_037_D18`: ``reject``,
   ``rejections``, ``send_back``, the kept set beside a signature,
   ``decision``) was retired by ADR-040 increment 5 (:need:`DEC_ADR_040_I5`)

   Since increment 8 (:need:`DEC_ADR_037_D29`): a ruling's request declined
   on the page (``decline``, ``declined``; ``signing/declines/<id>.json``),
   refused once the request is signed, spent, expired or declined, and
   never signed after; a declined request is neither spent nor open, so
   ``find`` still answers it for its digest and ``open_requests`` leaves it
   out

   **Never does:** verify a signature (``core/signing`` does); decide when a
   request is filed or a record written (``domains/signing`` does)

.. comp:: ``core/modelline``
   :id: COMP_CORE_MODELLINE

   **Owns:** which models a queue entry needs the user's signature for
   (ADR-037 increment 7, :need:`DEC_ADR_037_D22`): ``ModelLine``, a value
   of the model ladder (lowest first) and the minimum model, both
   configured text. A model's rung is the highest rung its text holds,
   through ``core/rules.forbidden_entry`` (ADR-030 D3's one match);
   ``needs_signature`` is true for a model at or above the minimum's rung,
   on no rung, or under a minimum on no rung, and false for no model or no
   minimum; ``why`` words it

   **Never does:** name a model or a host; read the user config (the CLI
   hands it the line); ask for a signature

.. comp:: ``core/errors``
   :id: COMP_CORE_ERRORS

   **Owns:** the error types, each carrying the process exit code it maps to,
   so a shim can tell a gate's refusal from a broken tool (cli.rst,
   "Conventions").

   **Never does:** decide when an error is raised.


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

``domains/``
~~~~~~~~~~~~

Each domain binds a state machine to a store and exposes the operations that
advance it. They are the only place where "what a session is" is encoded.

.. comp:: ``domains/session``
   :id: COMP_DOMAINS_SESSION

   identity, isolation, the push barrier, teardown, and the
   handoff note a session leaves for the next host session. Multiple
   sessions coexist on one machine, so this is the only domain with genuine
   cross-process concurrency, mediated by the locked registry. A session can
   be started parked (``start(parked=True)``, ADR-016 ruling 9): no host bound,
   a fresh identifier, recorded as put down so ``resume`` picks it up. It keeps
   the decisions a session declares (``decisions_add``, ``decisions_resolve``,
   ``decisions_remove``, ADR-018 D9, increment 5), an id checked against the
   decision types' prefixes through ``core/needs``; ``docs.decisions_recorded``
   reads them at the landing. It keeps a session's legs (ADR-014 D5,
   increment 4a): the repository leg is the record's own ``worktree``,
   ``branch`` and ``base``, and a store project adds a store leg, written at
   ``start`` with ``started_at_sha``, the store's ``HEAD`` then
   (:need:`DEC_ADR_014_B142`), whose
   ``lock_spans`` it opens and closes as the session's docs-lock units are
   granted and released (``docs_lock``, ``docs_unlock``, ``docs_wait``,
   ``docs_take_over``, which also writes the takeover into the previous
   holder's record, in whichever repository's state root it lives); landing,
   teardown and abandoning release every unit (``release_docs_lock``).
   Whether a holder's host is alive is the CLI's injected ``host_alive``.
   Increment 4b: the host's on-access grant, made for a session the call
   proves, with the heartbeat and the store leg brought in line with the
   lease record (``docs_access``); the lease and unit a read is recorded under
   (``docs_read_lease``); the hooks' heartbeat (``docs_heartbeat``); and what
   the turn context tells a session about its lease, read only
   (``docs_notice``: units passed to it, held, queued for). Increment 4c-2:
   a CLI write into a store's policy (``docs_write``), the on-access grant
   for every path a ``guidelines render``, ``guidelines baseline`` or
   ``init``'s starter is about to write, refusing the whole write when a unit
   cannot be had, and with no session admitting only units nobody holds or
   queues for.
   Increment 5a: how the store's last pull went (``record_store_pull``,
   ``store_pull``: ``stale`` after an offline pull, ``current`` after one that
   reached the remote), recorded by the CLI after it pulled (ADR-014 D7).
   Increment 5b: the landing record (ADR-014 D6, ``landing``,
   ``landing_state``): ``landing.store`` set by the release that leaves the
   session holding no unit (``docs_unlock``, after ``docs_releasable`` and the
   CLI's pull) and cleared when a unit is held again; a failed repo merge and
   the merge that lands (``record_repo_failure``, ``record_repo_landed``); the
   check of the record against the store before a finish
   (``store_landing_mismatch``, ``record_landing_override``); and ``abandoned``
   held while the docs landed and the code did not, unless forced, naming the
   store commits that stay (``landed_store_commits``), which ``reap_stranded``
   and ``repair`` respect. The repo merge's git steps stay the CLI's.
   ADR-014 increment 7a: a ``store migrate`` session's move
   (``record_migrate``, ``migrate``, with the marker ``core/storemigrate``
   keeps), whose landing record is kept whichever home the tree in hand
   resolves to (``store_root_of``, ``record_store_landed``), finished once its
   repository leg lands (``finish_migrate``) and its marker cleared when it is
   abandoned.
   ADR-021 increment 1: the project's steps due on an edge, run through
   ``domains/steps`` before the edge's gates read them (``run_steps``:
   ``session.before_merge`` into ``merged``, ``session.before_teardown``
   into ``torn_down``; ``transition(run_steps=True)``, which a forced edge
   skips); and ``teardown`` asking ``torn_down``'s gates before it removes
   anything, a refusal removing nothing, the advance reusing those verdicts
   (``_advance(judged=...)``). ADR-021 increment 2: the
   ``session.after_merge`` steps, run once the session is ``merged``
   (``run_after_merge``, which ``session merge`` calls after the
   fast-forward); their rules ride ``torn_down`` as the hold, judged and
   never run there, a merged session whose branch was deleted by hand
   included (BUG_144, :need:`DEC_ADR_021_B144`): the run it records at the
   merge carries the session's id, which is how the hold finds the merge
   without the branch.
   ADR-027 increment 1 (:need:`DEC_ADR_027_D1`, :need:`DEC_ADR_027_D11`):
   ``record_report``, how a session ended (``done``, ``blocked``,
   ``needs-user``), an event like a handoff, on the record's ``reports`` and
   as a standstill row, in any state; and ``vet_line``, the one check a
   handoff note, a report note and a queue entry's ``ref`` and ``brief`` go
   through.
   ADR-031 increment 1 (:need:`DEC_ADR_031_D2`, :need:`DEC_ADR_031_I1`):
   the final landing, written by ``teardown`` from the CLI's ``LandingStamp``
   in the save that moves a session with no deliverable open to
   ``torn_down`` (``Session.final_landing``); its ``carrier``, written once
   by the host's hook (``record_landing_carrier``); its one ``outcome``,
   written by the landing closer through the store alone
   (``record_landing_outcome``, ``landing_of``); and ``created``, when the
   session was started, which ``oracle chain status`` counts.
   The one-shot grants (``grant_override``, ``clear_override``,
   ``consume_override``): one naming a guideline is refused as
   ``core/rules.guideline_override_refusal`` answers over the running
   pipeline, and one the user gave over an overturn records it as ``over``
   (:need:`DEC_ADR_040_B203`).

.. comp:: ``domains/pipeline``
   :id: COMP_DOMAINS_PIPELINE

   one task's progress through the configured methodology.
   Scoped to a session; a session runs pipelines in sequence. Its evidence
   holds the judgement verdicts too (``record_verdicts``, append-only, refusing
   records checked in a state it has since left), which
   ``guidelines.verdicts_complete`` reads at the landing. The one change a
   record ever takes is the host's set-once stamp of the acting agent
   (``stamp_verdict_agent``, by the submission's token, A4 increment 8), which
   no gate reads. It hands the session's earlier pipelines to every gate's
   context, and answers for a session the digest of its change and the
   overturn standing on a rule (``change_of``, ``overturn_of``,
   :need:`DEC_ADR_040_B203`). Also owns the
   run-and-read seam — ``run_command``, ``child_env``, ``measure_coverage``,
   ``joined_selectors`` — module-level, so the sweep (ADR-010) spawns and reads
   the suite exactly as a recorded run does. ``run_command`` takes a timeout
   and an environment for a step (ADR-021 D1): with a timeout the command
   leads its own process group, which is killed whole when it runs past.
   ``advance`` runs the project's ``pipeline.enter.<target>`` steps first,
   unless forced (``run_steps``, ADR-021 increment 1), and a ``warn`` step's
   rule can be acknowledged like any rule (``rule_spec``). The gate receipt
   (:need:`ADR-026 <DEC_ADR_026>`): ``run_coverage`` signs the tree it
   measured before and after the run (``core/git.tree_signature``) into
   ``coverage_run.tree``, and ``gate_receipt`` reads that record against the
   tree now, the run's suite and ``coverage.meets_floor``, writing nothing.
   Every ``test_runs`` record is signed the same way (``tree``, ADR-032
   increment 5, :need:`DEC_ADR_032_I5`), so the ``fitness`` engine can tell a
   run over the tree in hand from one before the last edit.
   ``run_builds`` (:need:`DEC_ADR_041_I1`) runs each armed build through
   ``run_command``, bounded by ``methodology.gates.build_timeout``, signs
   the tree on both sides of each and appends ``core/builds.build_record``'s
   entry to ``evidence["build_runs"]`` (``_record_build_run``, under the
   record's lock), the adapter's output hazards read as a test run's are.
   Every run it records, a test, a coverage, a build and a lint run, also
   takes its adapter's reading of the resolved command
   (``Adapter.command_reading``, ADR-041 D6, :need:`DEC_ADR_041_I6`): its
   hazards mark the run as an output hazard does, a lint run's included in
   the ``hazards`` its record gains, and its notes join the run's note.
   ``run_lints`` (:need:`DEC_ADR_041_I2`) runs each armed lint the same way,
   with no bound, asks the ecosystem's adapter for its findings
   (``lint_findings``) and appends ``core/lints.lint_record``'s entry to
   ``evidence["lint_runs"]`` (``_record_lint_run``); both refuse an
   ``--ecosystem`` the project does not declare or has not armed through one
   check (``_armed_for``).
   The forbidden-model list the CLI injects (``forbidden_models``), handed to
   every gate on the rule context, and ``unchecked_agents``, the agents that
   ran with no model known, which ``pipeline status`` names
   (:need:`DEC_ADR_030_D3`, :need:`DEC_ADR_030_D4`). The design snapshot
   (:need:`DEC_ADR_032_I3`): ``advance``, on an edge from a ``design``-role
   state into one with neither the ``design`` nor the ``abandon`` role, asks
   ``core/rules.design_snapshot`` outside the lock and appends it to
   ``evidence["design_snapshots"]`` with the history row;
   ``design_snapshot_taken`` is the one the last advance took, which the CLI
   prints. ``record_landed`` (:need:`DEC_ADR_040_I3`): the commit a ``session
   merge`` landed, and when, set on the current pipeline as
   ``evidence["landed"]`` under the record's lock, which the oracle's Recent
   reviews feed reads.

.. comp:: ``domains/steps``
   :id: COMP_DOMAINS_STEPS

   a project's own steps, run (:need:`ADR-021 <DEC_ADR_021>` D3, D4,
   increment 1). Not an FSM. Runs one step in the tree its point names,
   through ``run_command`` with the step's timeout and ``INVARIANT_STEP``,
   ``INVARIANT_STEP_SESSION`` and ``INVARIANT_WORKTREE``, and for an
   after-merge step ``INVARIANT_MERGED_SHA`` (increment 2) (``run``), or every
   step due at a point (``run_due``); reads the outcome (``pass``, ``owed``
   for the step's ``owed_exit``, else ``fail``, a timeout and a tree that
   does not exist included); and writes it to ``steps.json`` under the
   record's lock: the run, kept to the last 20, an owed run's debt, and a
   pass clearing every open debt of its step. ``listing`` is what ``step
   list`` prints.

.. comp:: ``domains/sweep``
   :id: COMP_DOMAINS_SWEEP

   the whole suite on a cadence (ADR-010). Not an FSM, like
   ``stats``. Refuses outside the main checkout, on a detached HEAD or with a
   tracked change; runs the suite once through ``pipeline``'s seam; re-runs each
   new red alone, through the selector the adapter's ``selector_for`` builds
   from ``commands.test_one``'s template, a red with none kept and noted (red
   again is a new red, green alone is flaky, beyond 20 one
   ``suite:red``; :need:`DEC_ADR_041_I5`); files each new finding through ``workitem`` with ``sweep_key`` and
   ``sweep_range``, never a key an open item holds; writes one record under
   ``paths.sweeps``, scans it, and commits it with the items it filed, under a
   lock, never pushing. The first sweep on a branch is a baseline and files
   nothing; ``--dry-run`` writes nothing. Where the ruleset's plugins map
   names a plug-in, it runs the removal matrix after the suite
   (:need:`DEC_ADR_033_I4`): each run ``core/rules.removal_matrix`` names,
   alone, through the same seam and ``commands.test_one`` as ``pipeline
   test --selector``, recorded in the record's ``removal`` and filed like a
   red. Where the manifest declares ``targets``, it then runs each target's
   build and integration leg alone through ``run_command`` with the
   target's timeout (:need:`DEC_ADR_041_I3`): the leg's command filled by
   ``Manifest.target_command``, its outcome by ``core/sweep.leg_outcome``,
   an integration leg read by its ecosystem's adapter, a further
   ecosystem's from the ``adapter_for`` callable the composition root
   injects beside the runner; recorded in the
   record's ``builds``, a red leg filed as ``build:<target>`` or
   ``integration:<target>`` with its reason and failing tests, an owed one
   named in ``sweep run``'s output and never filed. Every run it makes, the
   suite, a re-run, a removal run and a leg, takes the adapter's reading of
   its resolved command (ADR-041 D6, :need:`DEC_ADR_041_I6`): a hazard there
   fails a leg and leaves a re-run or a removal run untrusted, a leg whose
   template carries the target's device is not asked whether one is named,
   and the reading's notes join the sweep's notes.

.. comp:: ``domains/workitem``
   :id: COMP_DOMAINS_WORKITEM

   ideas and bugs, their statuses, and the transitions between
   them, including a ruled transition whose rows record who ruled and on which
   commit, and a plain one whose rows record the commit it rests on
   (:need:`DEC_ADR_022_D1`); and what ``item new`` may set — an explicit id it checks is unspent,
   and the item's own keys it refuses (BUG_074). It changes an existing
   item's fields (``set_fields``, ``item set``; IDEA_051, :need:`DEC_ADR_023`):
   sets, adds to and removes from them in any state, refuses the item's own
   keys and any key the backend's ``field_refusal`` names, and records one
   field row per field changed, which names no ``from`` and ``to`` so the
   status walk never reads it as a move. Persisted through
   ``core/items`` into whichever backend the project uses. Before any write
   saves, it asks ``items.decisions_linked`` of the text the write adds (ADR-018
   D8, increment 5): a blocking verdict refuses the write, a warning is kept
   on ``warnings`` for the CLI to print, and ``transition --force --reason``
   passes it.
   It migrates (``migrate``, ADR-018 D14, increment 6): every item of the
   store and its closed store moved into another backend's stores, made on
   a staged copy and read back by ``core/items.differences`` before anything is
   written; with a closed store named, an item in a terminal state of its
   machine goes there. The source store and the manifest are not written.
   A body moves as written between backends of one body format, and from
   Markdown to rST is converted through ``domains/docs``'
   ``item_body_converter`` and read back as converted (ruling 20); each
   construct left unconverted is named by ``unconverted_in``'s line. rST to
   Markdown is refused for any item carrying a body.
   ADR-036 (:need:`DEC_ADR_036_D2`, :need:`DEC_ADR_036_D4`): it takes an
   injected ``RecordCommitter`` and a write guard (a context-manager
   factory, the lock). ``new``, ``transition``, ``set_fields``,
   ``add_residue`` and ``clear_residue`` save and then hand the backend's
   ``store_paths`` to the committer under the guard, with ``Backlog: <verb>
   <id>``; a note is kept on ``notes`` and never fails the write. With
   nothing injected (every builder but the CLI's item commands: the sweep,
   the queue, the oracle) it commits nothing and takes no lock.

.. comp:: ``domains/recordcommit``
   :id: COMP_DOMAINS_RECORDCOMMIT

   **Owns:** What commits a record's written paths, shared by the domains
   that write data records (:need:`DEC_ADR_036_D2`): the ``RecordCommitter``
   protocol (one operation, ``commit(paths, message)``, answering ``None`` or
   a note; a Strategy) and ``NoCommit``, its Null Object, moved here from
   ``domains/queue`` (:need:`DEC_ADR_035_I2`) so ``domains/workitem`` can
   take it too

   Since ADR-037 increment 5: ``record_verdicts`` appends, in its one write,
   the verdicts judged against the pin while the tree moved to
   ``evidence["pin_judgements"]`` (:need:`DEC_ADR_037_D16`); the signed
   records it also appended for a verdict request (:need:`DEC_ADR_037_D17`)
   went with that request in ADR-040 increment 5 (:need:`DEC_ADR_040_I5`), and a pipeline
   recorded before keeps its ``evidence["signatures"]`` as written

   **Never does:** Commit anything itself, or know git: the implementations
   are injected by the CLI

.. comp:: ``domains/signing``
   :id: COMP_DOMAINS_SIGNING

   **Owns:** the signed route of a ruling (:need:`DEC_ADR_037_D1`,
   :need:`DEC_ADR_037_D7`): ``RulingSigning`` picks the signer, finds or
   files the request for a confirmation's digest, has it announced, waits
   for its signature, verifies it, spends its nonce and appends the record
   to the log, over the ports it owns (``SigningDesk``, ``SignedLog``) with
   the clock, the sleep and the notice injected; ``SignerEnrolment`` turns
   a pending registration into a signer through an injected writer
   (:need:`DEC_ADR_037_D2`), refusing a revoked key; ``SignerApproval``
   does the same on a verified signature from a key of the registration's
   own name, spending its nonce through the ``NonceLedger`` port
   (:need:`DEC_ADR_037_D12`); ``revocable``, which key a revocation names
   and why it is refused (:need:`DEC_ADR_037_D13`)

   ``pick_signer``, D7's choice of the signer asked, which
   ``RulingSigning`` and ``cli/signed_entries`` share. Increment 5's
   ``VerdictSigning`` (:need:`DEC_ADR_037_D17`, :need:`DEC_ADR_037_D19`),
   its ``VerdictDesk`` port, ``Decided``, ``Returned`` and ``PlanChanged``
   were retired by ADR-040 increment 5 (:need:`DEC_ADR_040_I5`)

   Since increment 8 (:need:`DEC_ADR_037_D29`): ``RulingSigning`` reads a
   decline through ``SigningDesk.declined`` and answers ``Declined`` (the
   request and the user's note) beside ``Signed`` and ``Waiting``: at once
   for a found request declined and not expired, and at the next read
   during a wait

   **Never does:** ask at a terminal or know a file (the CLI and the stores
   do); write the ruling itself

.. comp:: ``domains/queue``
   :id: COMP_DOMAINS_QUEUE

   the queue's operations (:need:`ADR-027 <DEC_ADR_027>` D2,
   :need:`DEC_ADR_027_D10`). Not an FSM. A ``ref`` and a ``brief`` are vetted
   by the handoff note's own check (``domains/session.vet_line``); a ``ref``
   shaped like one of the project's work-item ids must name an item
   ``domains/workitem`` finds in no terminal state; a ``ref`` an open entry
   already holds is refused. Each edit goes through ``core/queue.editing``.
   The CLI writes through it; the oracle reads the record and never this.
   Increment 2 adds an entry's ``propose`` mode and the chain's writes the
   CLI makes for the watcher: ``begin``, ``mark`` and ``fail``, which marks a
   failed start and queues ruling 9's triage and one retry at the head in one
   locked edit (:need:`DEC_ADR_027_D18`, :need:`DEC_ADR_027_D20`).
   Increment 5 adds the backlog mirror (``mirror``: one idempotent
   reconcile over the main checkout's backlog, by rank), ``link`` and
   ``add --serves``, and ``after_reproduce``, which routes a reproduce-first
   session's verdict (:need:`DEC_ADR_027_D44` to :need:`DEC_ADR_027_D51`).
   ADR-027 increment 7 (ruling 22, :need:`DEC_ADR_027_D65` to
   :need:`DEC_ADR_027_D68`) adds waits: ``add`` with ``waits_on`` and
   ``wait_on``, each dependency checked before the lock is taken and again
   under it (an unknown entry, a work item that names no item, a label, the
   entry itself, a cycle and a dependency that can never finish are refused;
   an entry whose ref is a work item is stored as that item; a finished one
   is said in ``notes``); ``remove`` refusing an entry a queued entry waits
   on, naming the waiters; the mirror keeping such an entry; ``fail``'s retry
   carrying the failed entry's waits; and ``strand``, the chain's write that
   marks an entry whose wait can never finish failed with its reason
   (:need:`DEC_ADR_027_D78`). Since ADR-027 ruling 25 (BUG_194,
   :need:`DEC_ADR_027_D80`) ``wait_on`` and ``add`` (its ``waits_on`` and
   its ``retry_of``) refuse a write that closes a loop through
   ``core/queue.loop_through``, naming the loop and the wait to drop, and
   ``carrier_problems`` passes the queue's own loop judgement through.
   ADR-032 increment 6 adds the plan page's write (``render``,
   ``PageRendered``, :need:`DEC_ADR_032_I6`): under the queue's lock it
   reads the record, the need ids the docs project declares
   (``core/docformat.rst_directives`` over its ``.rst`` files, the types
   from ``core/needs``) and the live sessions' plans (through an inert
   store, as the mirror reads them), asks ``core/queue.render_page``,
   scans the text for privacy, and writes ``plan.rst`` unless a file
   without the marker is there. Every write above renders the page again in
   the same lock, after the record; a refusal never fails the edit and is
   kept in ``notes`` for the CLI to print. ADR-031 increment 3 places a
   session's ``add`` (``added_by`` a session, no ``at``) by rank among the
   queued ranked entries (the mirror's and those placed by rank), each
   ranked by its item in the main checkout's backlog, else by the ``rank``
   it carries, else last; it refuses a session's free label with no
   priority, and a user's ``priority`` or ``tier``. The mirror ranks its
   inserts against the same entries (:need:`DEC_ADR_031_D10`,
   :need:`DEC_ADR_031_I3`).
   ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D73` to
   :need:`DEC_ADR_027_D77`): ``requeue`` takes a position (``None`` keeps the
   entry where it stands; a user's Retry names 1, a yield the user's or none);
   ``done``, a queued or started entry closed by the user's ruling, refused
   for one already done or failed; ``add`` with ``retry_of``, checked under
   the lock against ``core/queue.live_retry`` (a failed entry of the same ref
   with no live retry), stored as the work's first entry and taking the
   failed entry's brief, waits and mode when none are given; the removal of
   a failed entry's live retry by that entry (``remove_retry``); and
   ``fail``'s triage brief filled with ``{entry}``, ``{ref}`` and
   ``{reason}`` only, never the retry's id.
   ADR-038 increment 1 (ruling 5, :need:`DEC_ADR_038_D3`,
   :need:`DEC_ADR_038_I1`): ``fail`` only marks the entry failed with its
   reason, queuing no triage and no retry; ``prune_triage`` removes every
   entry with ``triage_of`` (``queue prune --triage``), keeping and naming
   one a queued entry waits on; ``add_continuation`` puts a session's
   continuation at the head, ``resumes`` naming it (:need:`DEC_ADR_038_D5`).
   ADR-043 increment 5 (:need:`DEC_ADR_043_D9`, :need:`DEC_ADR_043_I5`):
   ``accept`` turns a queued entry of the ``propose`` mode into an ordinary
   one where it stands, its mode cleared and nothing else changed, under the
   lock and with ``expect_at`` checked as ``move`` and ``remove`` check it;
   an entry that is not queued or not a proposal is refused, writing nothing.
   ADR-035 increment 2 (:need:`DEC_ADR_035_D6`, :need:`DEC_ADR_035_D7`,
   :need:`DEC_ADR_035_I2`): the ``RecordCommitter`` protocol (one
   operation, ``commit(paths, message)``, answering a note when it could not
   commit; a Strategy) and ``NoCommit``, its Null Object, the default, both
   in ``domains/recordcommit`` since ADR-036 (:need:`DEC_ADR_036_D2`). After
   each write and its page render, and after ``render``'s own write, still
   under the queue's lock, the domain hands the queue file and the page to
   the committer injected by the CLI with ``Queue: <verb> <entry id>[,
   <id>...]``, the ids the edit changed; a note is kept in ``notes`` and
   never fails the edit. The queue's path is resolved under the lock. A page
   in a data store is rendered with no needs, every linked item plain text
   (:need:`DEC_ADR_035_D8`). It never imports ``core/stores``. ADR-035
   increment 4 (:need:`DEC_ADR_035_D7`, :need:`DEC_ADR_035_I4`): the
   ``QueueHome`` factory the CLI injects (an Abstract Factory: the
   manifest and the committer of one home, as the project stands now) is
   asked once the lock is held, by every edit, ``mirror`` and ``render``,
   and its pair replaces the domain's, so a writer that waited out a queue
   move's landing writes and commits in the new home; with none injected
   the domain keeps what it was built with.
   ADR-037 increment 7 (IDEA_087, :need:`DEC_ADR_037_D22` to
   :need:`DEC_ADR_037_D28`): the gate on an entry's model. ``EntryModels``,
   the port it owns (``line``, ``forbidden``, ``project``, ``sign``,
   ``verify``), injected by the CLI; ``add`` takes ``model`` (a retry's taken
   from its failed entry) and ``by``, refuses a model of the wrong shape or
   one the forbidden list holds, and, where ``core/modelline.ModelLine``
   says the model needs a signature, runs every check that writes nothing,
   asks ``sign`` with the add's planned confirmation outside the lock, and
   writes the entry with ``model`` and ``signed`` in the locked add;
   ``set_model``, a queued entry's switch (ruling 20); ``add_continuation``
   taking the model of the entry that started or continued the session, its
   own signature asked the same way (ruling 23); ``launch_model``, the model
   a window launched for an entry runs on (``LaunchModel``): the entry's
   below the line, else the entry's when ``core/queue.signature_problem``
   finds nothing, else none, with a note. With no port injected an entry
   naming a model is refused and the launch answers none: the gate fails
   closed. ADR-037 increment 8 (IDEA_084, :need:`DEC_ADR_037_D32`):
   ``add_continuation`` catches ``core/signing.SigningDeclined`` and queues
   the continuation with no model, its reason and a ``told`` line saying the
   model was declined; ``add`` and ``set_model`` let the decline through,
   writing nothing. BUG_196 (:need:`DEC_ADR_038_D16`): ``requeue`` and
   ``after_reproduce`` make ``core/queue``'s edits of those names under the
   lock, rendered and committed as before.

.. comp:: ``domains/guidelines``
   :id: COMP_DOMAINS_GUIDELINES

   the effects of the project's guidelines ruleset (ADR-012
   D12). Not an FSM. Today it renders the human checklist and the managed
   ``guidelines/index`` block in each instruction file (``guidelines render``),
   inserts that block alone for ``init`` (``insert_index``, writing only the
   blocks the same plan decided with the block inserted,
   :need:`DEC_ADR_040_D3`),
   and shows the checklist text without writing it (``guidelines show``). It
   writes what ``core/rules``' render plan (``plan_render``) decided, from the
   ruleset in the policy tree and into that tree: the tree in hand, or the
   store's main checkout under ``records.guidelines: store`` (ADR-014 D9,
   increment 4c-2), the instruction files staying the repository's. Before
   the first write it hands every path to the ``admit`` callable the CLI
   gives it, the session domain's ``docs_write``, so a write into a store's
   policy is made under the docs lock or not at all; it imports no other
   domain for it. The plan refuses, before any
   write: a target outside the project, the ruleset itself, a suffix that
   disagrees with ``docs.format``, a path exempt from isolation, an existing file
   without its marker, and rendered text with a privacy finding. It names
   whether the file it rewrote was current, stale, or hand-edited. In an
   instruction file it writes only between a block's markers: never a block
   nobody asked to insert, never over a hand edit without ``--overwrite-local``,
   and nothing at all past a malformed pair. It also records and prunes the
   ratchet baseline (``guidelines baseline``), writing what ``core/rules``'
   ``plan_baseline`` decided: never without ``guidelines.baseline``, never to
   another guidelines file or an exempt path, never text with a privacy
   finding, and never from a scan nothing could answer. It writes only the
   generated-file class (cli.md). And it performs the verdict submission
   (``guidelines verdict``, ``guidelines verdicts submit``, A4 increment 1): it
   asks ``plan_verdicts``, refuses the whole submission on any problem, and
   records what the plan accepted into the pipeline's evidence through
   ``PipelineDomain.record_verdicts``, writing nothing into the tree. Each
   accepted submission carries one random token (``new_submission_token``, A4
   increment 8) on every record, returned for the command to print. It shows
   how the verdicts stand (``guidelines verdicts show``, A4 increment 4) by
   returning ``read_standings``, the gate's own read, and writes nothing. And it
   shows the rules one phase selects (``guidelines show --phase``, A5 increment
   1): it resolves the file scope, named files read against the working
   directory and, with ``--touched``, ``core/rules``' ``touched_paths``, then asks
   ``core/guidelines``' ``select`` and ``render_selected``. It writes nothing, and
   refuses an unknown phase, ``--touched`` with no session and a named file
   outside the project (``SelectionRefused``). And it merges the default
   set into the configured ruleset (``merge_defaults``, ADR-032 increment
   1b, :need:`DEC_ADR_032_I1B`), the seed of increment 2's adopt writer: it
   is handed the defaults' text and the catalogue's (``domains/docs``'
   ``default_ruleset``, read by its caller, so it imports no other domain),
   asks ``core/guidelines``' ``merge_defaults`` (with ``layers`` and, since
   :need:`DEC_ADR_033_I7`, a ``plugins`` fill passed through; no command
   passes a fill), validates the result
   against the rule registry, admits the ruleset and the catalogue, then
   writes the ruleset and copies the catalogue beside it where none is
   there. It never rewrites a rule or a catalogue the project has, and
   refuses (``DefaultsRefused``) with nothing written where no ruleset is
   configured or the file is missing, or where the merge or its validation
   fails. ADR-032 increment 2 (:need:`DEC_ADR_032_I2`) adds the user's
   writes: ``plan_except``, ``plan_loosen`` and ``plan_retire`` plan a ruled
   exception, a ruled lowering (to ``warn``, or ``off`` to pause the rule)
   and a rule moved into ``retired`` (ADR-032 ruling 13) through
   ``core/guidelines``' edits, validated against the
   registry (``RulingEdit``, ``EditRefused``), and ``write_edit`` writes one
   only while the file is still the one planned, admitted first; the CLI
   confirms each at a terminal. A rule derived from the plugins map is
   refused by all three, naming the block and the baseline
   (:need:`DEC_ADR_033_I2`). ``plan_essential`` and ``plan_approve``
   (:need:`DEC_ADR_033_I5`) plan the user's two rulings on a plug-in map
   entry, ``essential`` and an external plug-in's ``approved``, through
   ``core/guidelines.set_plugin_ruling``, validated and written as the
   other rulings are. ``plan_adopt`` is ``guidelines adopt``'s
   plan (``Adoption``): with no ruleset, ``fresh_defaults``, the default
   set's files as a project with no ruleset gets them, which the docs
   starter writes too; with one, ``merge_defaults``' merge and each
   default's standing, ``--update`` applied through ``replace_default``.
   ADR-033 increment 1 (:need:`DEC_ADR_033_I1`): the merge and the fresh set
   carry the plugins block, and ``Adoption.plugins`` says it was added and
   its map names no plug-in yet.
   ``write_adoption`` writes the ruleset and the catalogue; the settings,
   the baseline and the render that follow are the CLI's sequence over
   this domain's ``baseline`` and ``render``.
   ADR-037 increment 1 (:need:`DEC_ADR_037_D4`): each ruling planner takes
   ``signed``, the signed record's id, and writes it as the ruled entry's
   fourth key; the CLI plans once without it (what is shown and signed) and
   again with it once the signature has verified. ADR-043 increment 1
   (:need:`DEC_ADR_043_I1`): ``plan_add`` plans ``guidelines add``, the
   user's ruling that adds rules of the project's own, from the text of a
   file the CLI read, through ``core/guidelines.add_rules``, refusing an id
   the parsed ruleset holds (a derived or paused rule included) and
   validating the result, as the other rulings are.

.. comp:: ``domains/overturn``
   :id: COMP_DOMAINS_OVERTURN

   **Owns:** the user's overturn of a recorded verdict (ADR-040 D9, ruling
   6, :need:`DEC_ADR_040_I4`): ``OverturnDomain.overturn(session, rule,
   note)`` checks the note (one line, 1 to 280 characters, privacy-clean
   through the scan the CLI injects), reads the session and its pipeline
   record, and decides by the session's state. Before the merge it appends
   the user's fail (``core/verdicts.overturn_record``), with the change as it
   stands (``PipelineDomain.change_of``, :need:`DEC_ADR_040_B203`), to the
   running pipeline through ``PipelineDomain.record_verdicts``, a second
   overturn accepted only where the standing one carries no change
   (``PipelineDomain.overturn_of``); after the landing it
   files the follow-up item and queues it auto at the head through the
   ``FollowUp`` port it owns (``filed``, ``file``, ``queue``), which the
   CLI's ``BacklogFollowUp`` implements over ``domains/workitem`` and
   ``domains/queue``, a Facade (``patterns.rst#gof.facade``) injected by
   the composition root (``patterns.rst#enterprise.dependency-injection``).
   It answers ``Overturned`` (``patterns.rst#domain.value-object``): the
   route, the rule, the status overturned, and the record or the item and
   entry. Every refusal is ``OverturnRefused``, exit 1, with nothing written

   **Never does:** know git, a backlog backend or the queue file (the port
   does); ask for a passkey (an overturn only tightens); import
   ``oracle/``, ``cli/`` or ``hosts/``

.. comp:: ``domains/memorystore``
   :id: COMP_DOMAINS_MEMORYSTORE

   validation, dedup, and index regeneration over the
   memory directory. Not an FSM; a set of invariants plus repair operations.

.. comp:: ``domains/docs``
   :id: COMP_DOMAINS_DOCS

   the architecture docs assessment (ADR-016 D1, D2, increment
   1), and adopting existing documentation (D7, D8, increment 4). Not an FSM. ``assess(manifest)`` returns an ``Assessment``: the gaps by
   check (``Gap``), the source areas (``Area``) from the adapter's
   ``source_areas``, from globs or from a declared list less ``exclude``, the
   documents read in sorted order, and a digest of every input; rendered as
   text or as JSON. The assessment is read-only: it writes nothing, and a check set off is
   absent and says so. ``plan_deliverables(assessment)`` (increment 2) is the
   all-at-once plan's lines: a missing-sections line first, then ``Document <area>`` per unnamed area; recording them is ``cli/onboarding``'s.
   ``owning_area(areas, path)`` (increment 3) places a project-relative file in
   the most specific area holding it, and ``Assessment.unnamed()`` and
   ``doc_for(area)`` say which areas no doc names and where one could be
   written; ``docs.area_documented`` reads all three. Adoption (increment 4,
   D7, D8) is its one write: ``plan_adoption`` answers an ``Adoption`` (the
   settings, the files, what a forced re-copy overwrites and the copies it
   keeps) or refuses; ``copy_adoption`` copies and writes the receipt,
   ``.invariant-adoption.yaml``, in the docs location; ``adoption_drift`` reads
   the receipt back into a ``Drift``, or ``None`` unless ``docs.adopt.mode`` is
   ``copy``. It writes no configuration: the CLI does. A decision record
   (ADR-018 D7, increment 5) is its fourth write: ``new_decision`` mints the
   next record page under ``<srcdir>/decisions/``, numbered past every page
   there (read by ``core/docformat.rst_directives``), and lists it in
   ``decisions/index.rst``'s toctree. The migration (D14, increment 6) is its
   fifth: ``migrate_adr`` and ``migrate_prose`` convert Markdown through
   ``core/mdconvert`` with the pandoc of the docs environment (``pandoc_of``,
   ``pandoc_call``), refuse a spent record number or an existing page before
   anything is written, and list each page in the nearest toctree; the
   Markdown is never deleted. For ``item migrate`` (ruling 20) it lends the
   same converter for item bodies, ``item_body_converter``, nested inside a
   directive, a link to an item's own file mapped to its need, and reads back
   where each construct left unconverted stands (``unconverted_in``); the
   work-item domain writes. The starter (D11) also writes the plan page
   from the empty queue (``core/queue.render_page``, ADR-032 increment 6),
   which its index's toctree names, and the
   guidelines ruleset with the mandate's two judgement rules where the
   project has none, taking its text and its parse from ``domains/guidelines``'
   ``fresh_defaults``, the adopt writer's (``DOCSD --> GDOM``, ADR-032
   increment 2), imported at call time. It writes it inside the docs project it starts,
   ``ruleset_location(<srcdir>)`` (ADR-020 D10), and names it in the
   starter's settings as ``guidelines.ruleset``. The default set's text,
   the shipped template filled with the configured ecosystems' source globs
   and the backlog's path and not yet stamped, is ``default_ruleset``: the
   one fill the starter writes from and the defaults merge
   (``domains/guidelines``' ``merge_defaults``) is handed
   (:need:`DEC_ADR_032_I1B`); it takes in the sections and rules of each
   ecosystem set a configured ecosystem brings (``ecosystem_sets``, the
   sets ``data/scaffold`` ships, read as data, :need:`DEC_ADR_041_I6`), and
   ``ecosystem_set_rules`` names those rules, which ``doctor`` says are not
   judged without a ruleset. Over a ``conf.py`` already
   there it writes nothing, and where that ``conf.py`` loads
   ``sphinx_needs`` its refusal is the adoption note of a hand-built docs
   project (BUG_128, :need:`DEC_ADR_018_B128`): adopted as it stands with
   ``docs.format: sphinx``, its vocabulary described in
   ``docs.needs.types``, ``decision_statuses`` and ``require_links``, never
   derived, with the directives its ``needs_types`` declares beyond the
   configured types; ``adoption_note`` gives the same where ``paths.docs``
   already exists inside such a project and the configuration is not
   ``docs.format: sphinx``. A new project's docs project is ``STARTER_SRCDIR``,
   ``invariant-docs/``, with ``STARTER_DOCS`` its ``paths.docs`` (ADR-020 D8),
   and ``refused_srcdir`` names the content folder, one of the ``sphinx``
   adapter's ``HOMES``, a ``paths.docs`` would make its source directory.
   The docs environment (ADR-018 D4) is another write: ``sync_venv`` fills
   ``<srcdir>/.venv`` through uv, syncing a file ``fully_pinned`` reads as
   every package pinned with ``==`` as written and resolving any other into
   the environment's lock first, then refuses an environment ``uv pip check``
   or ``sphinx-build --version`` fails, and only then records the
   requirements hash ``venv_state`` reads (BUG_124,
   :need:`DEC_ADR_018_B124`).

.. comp:: ``domains/stats``
   :id: COMP_DOMAINS_STATS

   what a session took and what it cost. Not an FSM either, for
   the same reason ``memorystore`` is not: there is no lifecycle to advance, but
   there is a store with invariants over it and operations that repair them.
   Owns the join from a host session to an invariant session, the rebuildable
   raw store, and the rendered report. See ADR-002.


``oracle/``
~~~~~~~~~~~

The Session Oracle: a machine-wide view of every session in every invariant
project (IDEA_012). Its seven increments have all shipped, and the web page
over Tailscale (IDEA_023) is shipping in increments; see
:doc:`oracle.md </architecture/oracle>`.

.. comp:: ``oracle/home``
   :id: COMP_ORACLE_HOME

   **Owns:** Where the user-level state lives: ``$INVARIANT_HOME``, else
   ``~/.invariant``; ``private_dir``, ``append_private`` and ``write_private``,
   which create a directory or file owner-only from the start

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D17`): ``record_brief``,
   the session's account of its brief (``met``, or ``left`` with its
   carriers), vetted as a report note is and kept on the record as ``brief``.

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D17`,
   :need:`DEC_ADR_031_D20`): ``add(increment=...)`` and ``name_increment``,
   the reference's shape checked; ``serving_session`` and ``carriers``, the
   entry a session serves and the problems of the carriers it names, read with
   the backlog's open items.

   ADR-037 increment 5's ``propose_verdicts`` and ``record_signed``
   (:need:`DEC_ADR_037_D17`) were retired by ADR-040 increment 5
   (:need:`DEC_ADR_040_I5`): a verdict is recorded only by ``submit_verdicts``.

   **Never does:** Create the home itself; read anything in it

.. comp:: ``oracle/index``
   :id: COMP_ORACLE_INDEX

   **Owns:** ``projects.json`` — every registered project once, keyed by its state root;
   register, remove, prune

   **Never does:** Read or write anything under a project's state root; store a
   clock time

.. comp:: ``oracle/attention``
   :id: COMP_ORACLE_ATTENTION

   **Owns:** ``<state_root>/attention/<host-id>.json`` — what one host session is waiting
   on, how its turn ended, its pid, the background work its turn left running
   (BUG_094), the person's prompts it counted and when the last began
   (``prompts``, ``prompted``, ADR-027 ruling 21); the write and clear rules
   per event, among them whether an agent's hand-back is a completion or the
   person's prompt, judged by whether its ledger holds the sender
   (``handed_back``, :need:`DEC_ADR_007_B164`); closing work the host
   learned ended outside a turn, only the entries the ledger holds and
   nothing else on the record (``background_ended``,
   :need:`DEC_ADR_007_B166`); leaving a wait of a kind the new wait says it
   keeps in place (``wait(..., keeps=)``, :need:`DEC_ADR_007_B176`); keeping
   the pid a ``SessionEnd`` clears as ``last_pid``, and marking an ended
   conversation started again (``host_started``,
   :need:`DEC_ADR_038_D17`)

   **Never does:** Decide what a hook event means (the host adapter does);
   lock; raise into a hook (the CLI guards every call)

.. comp:: ``oracle/scan``
   :id: COMP_ORACLE_SCAN

   **Owns:** One read-only snapshot per registered project: live sessions with their
   hosts nested, orphan hosts, leaked worktrees, and one error row per project
   or record that cannot be read; host liveness (pid exists, and is still the
   host); the cache that keeps a repeat scan cheap; in a store project, each
   session's place in the store's docs lock, its held units with age, queue,
   staleness and whether a release passed them to it unseen, and the unit it
   queues for (``docs_lock_views``, ADR-014 D5, increment 4b); whether a lease
   holder's host is alive, read from the attention sidecar
   (``lease_host_alive``, which the CLI hands the session domain too); the
   project's open step debts on each live session row (``step_debts``,
   ADR-021 D4, increment 1), left out of a row's document when there are
   none; the session's latest report on its row (``report``,
   :need:`DEC_ADR_027_D11`), left out when it has made none. Since ADR-042
   increment 5 (:need:`DEC_ADR_042_I5`), ``WindowProbe``, the port the
   attachable windows are read through (``attachable()``: each one's tty to
   the name it is attached by), handed to ``ScanCache`` as ``windows`` and
   asked once per ``ttl``; a live host with a tty in it carries ``attach``,
   that name, else ``None``. Since BUG_201 (:need:`DEC_ADR_038_D17`), whether
   the process behind an ended conversation is gone, asked of its record's
   ``last_pid``: the ended flag alone never says so

   **Never does:** Write anything; name a state; import ``hosts/`` (host facts
   arrive through the injected ``HostProbe`` and ``WindowProbe``)

.. comp:: ``oracle/signals``
   :id: COMP_ORACLE_SIGNALS

   **Owns:** ``classify(row, now, thresholds)``: alerts (waiting, gate blocked, stuck,
   finished, error, and ``docs_granted``: a docs-lock unit passed to the
   session, once per hand-over) and markers (among them ``docs_queued``, a
   place in a docs-lock queue), each with a stable key; ``turn_state``,
   whether a host is mid-turn (busy, waiting, or background: its turn over
   while work it started runs on, BUG_094), the one answer the class, the
   signals, the gate cache and the panel read (BUG_087); ``background_work``,
   what a background host waits on; which attention wait speaks for a host
   (``_record_wait``: none for a host whose pid sources disagree,
   :need:`DEC_ADR_007_B176`); the ``stuck`` marker of cause ``window`` on the
   row of a chained job whose window is gone and that nothing will reopen,
   from the lost job ``classify`` is handed (:need:`DEC_ADR_038_D22`)

   **Never does:** Read a store, a process table or the wall clock

.. comp:: ``oracle/recommend``
   :id: COMP_ORACLE_RECOMMEND

   **Owns:** ``recommend(row, signals)``: one next step as label, argv, cwd and kind;
   ``assess`` joins rows, signals and steps into the ``oracle list --json``
   document, handing ``classify`` the chain's lost jobs as it is handed the
   gates' answers (:need:`DEC_ADR_038_D22`); ``row_label``, the one name a
   row is shown by

   **Never does:** Run anything; answer a prompt

.. comp:: ``oracle/watcher``
   :id: COMP_ORACLE_WATCHER

   **Owns:** The tick: scan, assess, the atomic ``oracle/snapshot.json``, and the
   rising-edge de-dup ledger ``oracle/alerts.json`` that decides what notifies;
   the loop that survives a failed tick; running the chain step it was given
   after the alerts (``TickResult.chain``, ADR-027 increment 2), and, since
   ADR-042 increment 6 (:need:`DEC_ADR_042_I6`), the reaper it was given
   after the chain step (``TickResult.reaped``)

   **Never does:** Decide what a signal means (``signals`` does); know how a
   notification is delivered; write under a project's state root itself (the
   chain step's queue writes are the CLI's ``ChainHands``); decide which
   window ends (the reaper does)

.. comp:: ``oracle/gates``
   :id: COMP_ORACLE_GATES

   **Owns:** ``GateCache``: what each idle session's pipeline owes (idle by
   ``signals.turn_state``), evaluated by the domain over an inert store, off
   the tick, once per fingerprint, at most two at a time, with a timeout that
   keeps the last answer; ``GateReport``, the data ``recommend`` reads;
   ``evaluate_row`` takes the forbidden-model list in force from the CLI
   (``forbidden_for``), as it takes the instruction files
   (:need:`DEC_ADR_030_D4`)

   **Never does:** Write anything; evaluate while a turn runs; persist an
   answer; raise an alert

.. comp:: ``oracle/notify``
   :id: COMP_ORACLE_NOTIFY

   **Owns:** The ``Notifier`` protocol and ``Notification``; ``OsascriptNotifier``, with
   the quoting injected; ``FanOutNotifier``, every channel in order, each on its
   own, delivered once one delivered, with each channel's ``Outcome``
   (:need:`DEC_ADR_027_D38`); ``NobodyToNotify``; ``RecordingNotifier`` for tests

   **Never does:** Import ``hosts/``; decide what deserves a notification

.. comp:: ``oracle/push``
   :id: COMP_ORACLE_PUSH

   **Owns:** web push (:need:`ADR-027 <DEC_ADR_027>` increment 4, ruling 17,
   :need:`DEC_ADR_027_D38` to :need:`DEC_ADR_027_D43`): ``PushBook``, the
   owner-only ``<oracle home>/web/push.json`` (the VAPID key pair and each
   paired device's subscriptions); ``check_subscription``, which keeps only an
   endpoint of a known push service; ``payload``, the banner's own text;
   ``encrypt`` (RFC 8291 ``aes128gcm``) and ``vapid_authorization`` (RFC 8292
   ES256); ``PushNotifier``, one more notifier behind the seam, with its
   timeout, its rest after a failure and the pruning of a gone subscription;
   ``urllib_post``, the real POST the CLI injects.

   **Never does:** import ``hosts/``; reach the network except through the
   injected POST; send to a device that is no longer paired; send anything but
   the banner's title, subtitle and message; keep the key anywhere but its
   owner-only file.

.. comp:: ``oracle/launchd``
   :id: COMP_ORACLE_LAUNCHD

   **Owns:** The LaunchAgent: ``plist_for`` (absolute interpreter, explicit ``PATH``, log
   under the home), ``search_path`` (each agent's ``PATH`` from where its
   programs are found, a well-known fallback, and the programs found nowhere,
   ADR-028), ``LaunchdInstaller`` (install, reinstall, uninstall, status, the
   interpreter and programs checks ``doctor`` runs), ``RecordingLaunchctl`` for
   tests. Since ADR-042 increment 4 (:need:`DEC_ADR_042_I4`) ``tmux`` is one
   of both agents' programs: the watcher's crash resume and the page's start
   launch into tmux.

   **Never does:** Run ``launchctl`` except through its injected runner; import
   the watcher

.. comp:: ``oracle/dashboard``
   :id: COMP_ORACLE_DASHBOARD

   **Owns:** What ``oracle tui`` shows: the snapshot while it is fresh, else an
   in-process scan behind a banner; each row as a line with its tone; the
   ``ALERT`` / ``note`` / ``ok`` flag ``oracle list`` prints too

   **Never does:** Import Textual; run anything

.. comp:: ``oracle/actions``
   :id: COMP_ORACLE_ACTIONS

   **Owns:** A recommendation as a confirmable ``Step``, the exact lines the confirm
   modal shows, the refusals (a waiting row, a non-``invariant`` argv, a
   missing cwd), and the dispatch of a confirmed step to an injected runner or
   terminal launcher; ``run_subprocess``, the real runner

   **Never does:** Import ``hosts/``; run a step nobody confirmed; answer a
   prompt

.. comp:: ``oracle/tui``
   :id: COMP_ORACLE_TUI

   **Owns:** The Textual app: the table, its refresh, and the confirm, info and output
   modals. Imported only by ``oracle tui``. Its "New session" Start binds the
   model and the effort level the confirm showed (:need:`DEC_ADR_030_D6`,
   :need:`DEC_ADR_039_I1`)

   **Never does:** Decide what ``dashboard`` and ``actions`` decide

.. comp:: ``oracle/web``
   :id: COMP_ORACLE_WEB

   **Owns:** ``oracle web``: the Tailscale-only bind and its discovery, the ``Host``
   check, the page's view and freshness, ``WebApp`` (requests to responses, the
   ``Origin`` rules) and ``WebServer`` (the stdlib server, one per address,
   with a socket timeout and caps on headers and connections; over HTTPS, TLS
   per connection with the certificate ``tls`` keeps, and only a redirect for
   plain HTTP). Since ADR-027 increment 4, the service worker's route and a
   device's push subscribe and unsubscribe, through ``push``'s book
   (:need:`DEC_ADR_027_D41`). Since ADR-029 increment 1, each live window's
   last message, read through the injected ``SessionTalk`` on a paired
   device's state read and handed to the panel (:need:`DEC_ADR_009_D17`).
   Since increment 2, ``GET /api/session``: one row's live window read on
   demand, ``unchanged`` on the same cursor, at most 512 KiB
   (:need:`DEC_ADR_029_D21`). Since ADR-040 increment 3, the landings read
   through the injected ``Reviews`` on every state read, a failed read
   handed to the panel as an error, and ``GET /api/review``: one landing's
   verdicts (:need:`DEC_ADR_040_I3`), sorted and worded by the panel as that
   landing's screen since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`); since
   ADR-040 increment 4, each verdict's
   overturn key where the page may act, and ``/api/confirm``'s ``note``
   handed on with an overturn's key (:need:`DEC_ADR_040_I4`)

   **Never does:** Bind the wildcard; answer an unpaired device with anything
   but "not paired"; decide what may run; offer push over plain HTTP; read a
   transcript before the token verifies, or put its text in the document

.. comp:: ``oracle/signing``
   :id: COMP_ORACLE_SIGNING

   **Owns:** the page's side of signed rulings (:need:`DEC_ADR_037_D9`):
   ``SigningPage``, the Signatures view (the open requests with what each
   signs, the pending registrations, the registered signers by name and date
   and never by key (:need:`DEC_ADR_037_S1`), whether this server offers
   signing and why not), the creation options and their challenges, and the attestation
   and the assertion posted back, each checked with ``core/signing`` before
   it is kept in the signing home. Since increment 3
   (:need:`DEC_ADR_037_D12`, :need:`DEC_ADR_037_D15`): which pending
   registrations a registered key of their name may approve, and the
   approval posted back, asked of ``domains/signing.SignerApproval``, which
   writes the signer through the writer the CLI injects, audited

   Increment 5's verdict request card (:need:`DEC_ADR_037_D18`: its
   rejections, its sending back, the kept set's signature) was retired by
   ADR-040 increment 5 (:need:`DEC_ADR_040_I5`)

   Since increment 8 (:need:`DEC_ADR_037_D30`): a ruling's request declined
   with an optional note, no passkey, audited as ``signing-declined``

   **Never does:** write a ruling (the command does); write a signer other
   than by an approval that verified; revoke a key (``guidelines signer
   revoke`` does, at a terminal); offer signing over plain HTTP; import
   ``hosts/``

.. comp:: ``oracle/talk``
   :id: COMP_ORACLE_TALK

   **Owns:** The host-neutral half of the page talking to running sessions
   (:need:`DEC_ADR_029_D4`). Increment 1: the ``SessionTalk`` protocol with
   ``conversation`` only, ``TalkHost``, the shapes of a conversation it
   reads, and ``last_message``, Claude's newest text and the prompt it
   answers (:need:`DEC_ADR_029_D14`). Increment 2: ``turns``, the newest 40
   entries served to the Conversation screen, capped again, a stop among them
   said; ``read_turns``, ``cursor`` and ``offered`` (:need:`DEC_ADR_029_D21`,
   :need:`DEC_ADR_029_D22`)

   Since increments 3 to 6, ``Talker``: what a paired device sends, stops or
   answers, held, checked against a fresh scan, typed through the seam and
   confirmed by its receipt; a permission answer through its confirm nonce,
   and an always's rule handed to ``phonerules`` (:need:`DEC_ADR_029_D50`
   to :need:`DEC_ADR_029_D53`)

   **Never does:** Import ``hosts/``; write a session's text anywhere; put it
   in the ``assess`` document

.. comp:: ``oracle/phonerules``
   :id: COMP_ORACLE_PHONERULES

   **Owns:** ``web/phone-rules.json``, every "always allow" given from a phone
   (ADR-029 ruling 12, :need:`DEC_ADR_029_D54`): add an entry for the rule an
   always's receipt found, list them, remove one through an injected
   ``remove_rule`` and drop its entry, a device's entries for ``revoke``, and
   the page's removal nonce

   **Never does:** Import ``hosts/``; edit a Claude settings file itself;
   list a rule added at the Mac; put a rule's text in the audit log

.. comp:: ``oracle/talkdrift``
   :id: COMP_ORACLE_TALKDRIFT

   **Owns:** What the page's reads of running sessions could not read
   (ADR-029 ruling 11, :need:`DEC_ADR_029_D57`): ``NotingTalk``, the decorator
   on the ``SessionTalk`` the CLI hands the page and the ``Talker``, which
   forwards every call unchanged and notes a read that stopped at a shape it
   did not know, answered ``Unreadable`` or raised; ``TalkDrift``, the
   in-memory ledger of those notes (the host's reason and the Claude Code
   version, first and last met), bounded and aged, and its report for
   ``oracle/web.json``

   **Never does:** Import ``hosts/``; note a session's text or an
   exception's message; change what a read answers; write a file

.. comp:: ``oracle/webactions``
   :id: COMP_ORACLE_WEBACTIONS

   **Owns:** The page's confirm-first actions over ``actions``: the confirm view, the
   single-use nonce bound to device and row, the action re-derived from a fresh
   scan, one at a time per row, its polled result, and the audit log
   ``web/actions.log``. Since ADR-027 increment 3, a chain action on the same
   path: named by its chain key, derived by ``chainview`` from a fresh read
   through the injected ``ChainReader``, one per project at a time. A start's
   nonce binds the model and the effort level its confirm showed
   (:need:`DEC_ADR_030_D6`, :need:`DEC_ADR_039_I1`). Since ADR-040 increment
   4 (:need:`DEC_ADR_040_I4`), an overturn on the same path: named by its
   key with the note the confirm carries, derived by ``reviewactions`` from
   the landing read again through the ``Reviews`` port the CLI injects, the
   note bound into the nonce with the step, one per landing at a time.
   A keyed action, a chain action's, an overturn's or, since ADR-042
   increment 5 (:need:`DEC_ADR_042_I5`), an Open in Terminal's, is found in
   one table of key parsers and their confirm and act (``_keyed``), and every
   confirmed step runs through one reserve, audit and spawn (``_launch``).
   Open in Terminal's step is derived by ``attach`` from the fresh read
   alone, and its job is keyed by its row

   **Never does:** Run an ``argv``, ``cwd`` or environment a client sent; add a
   refusal of its own; answer a prompt

.. comp:: ``oracle/webpage``
   :id: COMP_ORACLE_WEBPAGE

   **Owns:** The page's HTML, inline CSS and script, with its self-refreshing loop, and
   the small "not paired" and pairing pages; since ADR-027 increment 4 the
   service worker and the Notifications row's opt-in (:need:`DEC_ADR_027_D42`);
   since ADR-029 increment 1, a session's last message drawn as text and its
   "Show all" (:need:`DEC_ADR_009_D17`); since increment 2, the Conversation
   screen, its 2-second read, and the drop of every session text after 60
   seconds in the background (:need:`DEC_ADR_029_D24`); since ADR-037
   increment 1 the Signatures section, and since BUG_175 its passkey
   registration's options held before the tap, so each credential call is
   the tap's first deed (:need:`DEC_ADR_037_B175`). Since ADR-040 increment
   3 (:need:`DEC_ADR_040_I3`), the Recent reviews section and the Chain
   screen's reviews: each landing's card, opened to read its verdicts drawn
   in the verdict inset (``verdictInset``, the retired verdict card's,
   :need:`DEC_ADR_040_I5`), the Reviews tile's unseen
   count from the landings this browser opened, kept in its own storage;
   the summary strip draws every tile alike from the view (a tile's
   ``unseen`` card ids, the screen it ``opens``), testing no tile's id.
   Since increment 4 (:need:`DEC_ADR_040_I4`), an opened card's
   "Overturn…" on each offered verdict, its note field (held from a redraw
   while it has focus, as the signing fields are) and the confirm sheet it
   opens with the note. Since ADR-042 increment 5 (:need:`DEC_ADR_042_I5`),
   a detail's "Open in Terminal…", a secondary button under "Open
   conversation" that opens the confirm sheet for the key the view gives.
   Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`): the overview's
   "Nothing here needs you" list, each row opening the screen it names, the
   Reviews screen (Worth a look's cards, All clear's periods, each landing
   a disclosure read as the feed's card was) and the Chain screen's Reviews
   row, in place of the Recent reviews section, the Reviews tile, its
   unseen count and the browser's store of opened landings, which went.
   Since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`): a landing's own
   screen, opened by a Worth a look card or a period's row in place of the
   disclosure and the verdict inset: Did not pass, Passed with each rule
   opening in place to its note, cited lines and Overturn…'s field, and
   Technical details; the way back to the Reviews screen as it was left; and
   the note field's hold ended by going to another screen.
   Since ADR-043 increment 5 (:need:`DEC_ADR_043_I5`): a proposal card's
   actions in the chain card's two-column grid, the fold row of a project's
   further proposals (a 64 px list row with a chevron opening its Chain
   screen), and the Chain screen's Proposed rows with one pill per offered
   action, wrapping as a queue row's controls do; an overview card's drawing
   is picked from a table by the card's kind, the full card the default

   **Never does:** Load anything from another origin; turn a row's text, or a
   session's, into markup; ask, fetch or wait before a tap's credential call

.. comp:: ``oracle/devices``
   :id: COMP_ORACLE_DEVICES

   **Owns:** ``web/devices.json``: one-time pairing codes and paired devices' token
   hashes; issue, redeem, verify, list, revoke

   **Never does:** Store a token or code in the clear; let a device in when the
   file cannot be read

.. comp:: ``oracle/webservice``
   :id: COMP_ORACLE_WEBSERVICE

   **Owns:** The loop behind ``oracle web --wait``: wait for the tailnet, bind and follow
   it, keep the certificate due and swap a renewal in; its report
   ``oracle/web.json``, and the status and doctor wording. Since ADR-029
   increment 7, ``talk`` in the report from the ledger's report it is handed,
   and ``talk_text``, the words of ``doctor``'s ``oracle talk`` row
   (:need:`DEC_ADR_029_D58`, :need:`DEC_ADR_029_D59`)

   **Never does:** Bind outside Tailscale's ranges; exit for a missing tailnet;
   ask launchd anything

.. comp:: ``oracle/tls``
   :id: COMP_ORACLE_TLS

   **Owns:** The page's certificate from Tailscale's CLI, through stdout; the kept
   ``web/tls/oracle.pem``, owner-only; when it is due; the certificate and
   context a listener serves, swapped together

   **Never does:** Run ``tailscale`` except through its injected runner;
   replace a good pair with one that does not load

.. comp:: ``oracle/closehost``
   :id: COMP_ORACLE_CLOSEHOST

   **Owns:** ``oracle close-host`` (IDEA_027 increment 6, ADR-009 D15): every fact of a
   leftover host checked again at the moment it runs, one SIGTERM and a bounded
   wait, then its Terminal tab closed when only its shell is left;
   ``HostSeams``, the record reader, ``ps``, ``kill 0``, the signal and the tab
   closer, all injected. Since ADR-031 increment 6 (:need:`DEC_ADR_031_D16`),
   ``HostSeams.self_closing``, read before the signal: a window invariant
   launched closes itself, so its tab is not closed and the last line says so.
   Since ADR-042 increment 1 (:need:`DEC_ADR_042_D2`, :need:`DEC_ADR_042_I1`),
   the forced end ``end_then_close_tab`` takes when its caller passes
   ``force_after``: the one SIGTERM, that many seconds, then SIGKILL to the
   one pid through ``HostSeams.kill`` (``send_sigkill``) and
   ``KILL_WAIT_SECONDS``; a seam set with no ``kill`` keeps the grace.
   ``close_host`` takes the same ``force_after`` and hands it on after its
   checks: ``oracle close-host``, the page's confirmed Close, passes
   ``oracle.chain.kill_after`` from the project it runs in (ADR-042 ruling 9).
   Since ADR-042 increment 4 (:need:`DEC_ADR_042_I4`) the self-closing mark
   is read for any window with a tty, not only one Terminal owns, so a
   window in a tmux session, which ends with its launch file, gets no tab
   close and its last line says the window closes itself.

   **Never does:** Import ``hosts/``; read a setting (the bound is its
   caller's); send SIGKILL unless its caller passed ``force_after`` (the
   hand-over's end and ``oracle close-host`` do), or any signal to a group;
   close a tab before Claude has exited

.. comp:: ``oracle/build``
   :id: COMP_ORACLE_BUILD

   **Owns:** whether this long-lived process still runs the invariant that is
   installed (BUG_089): the digest it started from against the installed
   tree's, so the watcher and the web page re-exec themselves on code or data
   skew.

   **Never does:** restart anything itself; the caller decides.

.. comp:: ``oracle/panel``
   :id: COMP_ORACLE_PANEL

   **Owns:** the control panel's view model (IDEA_027, ADR-009): the groups by
   attention, the counts and every word the phone shows, decided from
   ``oracle/recommend``'s ``assess`` document alone, so it is pure and tested
   without a browser. The screens it draws are the ``ui`` needs of
   :doc:`oracle-panel`. A session's "Technical details" name each step its
   project owes (ADR-021 D4, increment 1). Given the chain's read
   (``chainview``), the chain's Needs-you cards, each project's chain line and
   its Chain screen, and the chain actions' confirm words (ADR-027
   increment 3). Since ADR-029 increment 1, which live window each row's
   last message is read from (``excerpt_hosts``), and the excerpt on a card,
   a leftover window's row and the detail's "Last message", folded past 1200
   characters (:need:`DEC_ADR_029_D18`); since increment 2, a detail's "Open
   conversation" and the Conversation screen's head (``conversation_head``,
   :need:`DEC_ADR_029_D23`). Since ADR-031 increment 4, a landed window
   ending itself or still working on Now, the windows kept open on the chain
   line and the day's starts under What is going on
   (:need:`DEC_ADR_031_D13`). Since ADR-027 increment 7, a queue row's "Waits
   on …" words (:need:`DEC_ADR_027_D70`). Since ADR-040 increment 3, the
   Recent reviews words (``reviews_view``, ``review_verdicts``): one card per
   landing, the Reviews tile with its cards' ids, the Leftovers tile with
   the screen it opens, and a read that failed (:need:`DEC_ADR_040_I3`).
   Since increment 4, an overturn's confirm words (``overturn_confirm_words``)
   and its result's deed (the ``overturn`` row of the step table, which
   ``step_words`` reads as it reads every command's), a verdict's overturn key and an overturn record's
   "Overturned by the user" (:need:`DEC_ADR_040_I4`).
   Since ADR-042 increment 3 (:need:`DEC_ADR_042_D11`), the Chain screen's
   Now card carries the idle chain's Start button: a "Nothing is running"
   card of its own, or beside a landed or waiting window's line. Since
   increment 5 (:need:`DEC_ADR_042_I5`), a detail's ``attach``, "Open in
   Terminal…" with its key, where the page may act and the row's live
   window is attachable (``attach.offer``), and its confirm words
   (``attach_confirm_words``) and deed (the ``attach`` row of the step
   table); the keyed actions' confirm words share one shape
   (``_sheet_words``). Since ADR-027 ruling 25 and ADR-038 ruling 14
   (:need:`DEC_ADR_027_D81`, :need:`DEC_ADR_038_D13`): one Needs-you chain
   card per loop on a project's queue, from the existing chain card, naming
   the entries, the loop and the wait to drop and where to act, past three
   in a project folded into one counted card; "In a loop: <words>" on each
   entry's line; the chain's status "held by a loop" on the Projects row and
   the Chain screen, whose first sentence names the loop and the wait to
   drop, or " · a loop holds it" after another status.
   Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`): the "Nothing here
   needs you" list's Reviews and Leftovers rows (``information``), the
   Reviews screen's words (``reviews_screen``: Worth a look, All clear by
   period, the quiet card, the kept line) from the read's ``why``,
   ``counts`` and ``no_commit``, and a superseded verdict's "judged
   again", in place of the Recent reviews words, the Reviews tile and the
   Leftovers card. By the user's ruling of 2026-12-11: a landing's title
   and a session card's through one function (``session_title``: the name
   without its id, else the task, else "Unnamed session", never the id); a
   verdict's head by its rule's title, as the read carries it, with its
   status in words; each rule's id a line of the landing's Technical
   details; Overturn…'s confirm by the rule's title.
   Since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`): each landing's screen
   head by its id (``reviews_screen``'s ``landings``: the kicker, the title,
   the chips, the line, the ruling it landed under, the commit and session
   for Technical details) and its verdicts as that screen draws them
   (``landing_verdicts``, in place of ``review_verdicts``: the standing fails
   as cards, the passes and the not applicable as rows, a superseded verdict
   as a line of its rule's, the Technical lines).
   Since ADR-043 increment 5 (:need:`DEC_ADR_043_I5`): a proposal card's
   chip "Proposed by a session" (where the project's chain setting makes
   the proposal, from the queue or the backlog), its note (with why Start
   now… is not
   offered while the chain follows a start, and the held sentence for an
   entry the project's chain setting proposes), its Add to queue…, Start
   now… and Dismiss… as the read offers them, no card for a proposal with
   none of them, past three in a project one
   fold row opening the Chain screen; the Proposed rows' same note and
   actions, saying when it can start where there is no action; the sheets of
   ``accept``, ``add_item`` and ``dismiss``. Since ADR-046 increment 4
   (:need:`DEC_ADR_046_D21`): a Now card per running task (``now_cards``), and
   the project's line counting them

   **Never does:** read a project, open a ruleset, run a step, read a transcript, or render
   HTML (``oracle/webpage`` does).

.. comp:: ``oracle/reviews``
   :id: COMP_ORACLE_REVIEWS

   **Owns:** the Recent reviews feed's read (ADR-040 D8,
   :need:`DEC_ADR_040_I3`): ``Reviews``, the read-only port the page reads
   landings through (``read``, ``verdicts``); ``ReviewReader``, its
   implementation over each registered project's state root through an
   ``InertStore``: the sessions whose history reached ``merged`` inside the
   project's ``oracle.reviews.days``, each with every pipeline's verdicts and
   its landed commit; and ``verdict_view``, one verdict as the landing's
   screen shows it. ``Reviews`` is a port of the Repository
   pattern (``patterns.rst#enterprise.repository``), implemented by
   ``ReviewReader`` and injected by the CLI, the composition root

   Since ADR-040 increment 4 (:need:`DEC_ADR_040_I4`): ``verdict_view``
   carries ``by``, ``user`` for the user's overturn (a record carrying
   ``overturned``), else ``None``

   Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`): each landing's
   standing verdicts (the last on each rule; an earlier one marked
   ``superseded``) and their counts; why it is worth a look (``why``: an
   overturn whose follow-up, found in the project's queue, has not landed;
   a standing fail; the user's ruling, read from the session's and its
   pipelines' records); and whether its commit was kept (``no_commit``
   against ``COMMIT_KEPT_SINCE``). By the user's ruling of 2026-12-11
   (:need:`DEC_ADR_043_D8`'s last point, brought forward): each rule's
   title, read from the project's ruleset with its state root
   (``ProjectSettings.titles``, through ``core/guidelines.load``), carried
   by ``verdicts`` as each verdict's ``title``, the id where the ruleset no
   longer holds the rule; and a landing's ``name`` (``None`` for a session
   with none) beside its last pipeline's ``task``

   Since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`): ``verdict_view``
   carries the condition a not applicable verdict met as ``na``, apart from
   the lines it cites, so the panel can word it

   **Never does:** Write anything; import ``hosts/``; word what the panel
   says; decide what a verdict means

.. comp:: ``oracle/reviewactions``
   :id: COMP_ORACLE_REVIEWACTIONS

   **Owns:** the Recent reviews feed's one action, Overturn… (ADR-040 D9,
   :need:`DEC_ADR_040_I4`): its key, ``<project>|review:overturn:<session>:<rule>``
   (``action_key``, ``parse_key``, ``job_row``: one overturn per landing at
   a time); which verdicts of a landing offer it (``offers``: the latest of
   each rule whose status is ``pass`` or ``na``); and the step
   (``derive``): from a fresh read of the landing through the ``Reviews``
   port, ``invariant guidelines verdicts overturn <session> <rule> --note
   <text>`` in the project's root, as a ``chainview.Derived``, or why not.
   Pure but for the port's read. Since ADR-043 increment 3, the step's
   facts carry the verdict's rule ``title`` from that read, for the
   confirm's words (:need:`DEC_ADR_043_I3`)

   **Never does:** Run or write anything; import ``hosts/``; word what the
   panel says; check the note beyond its length (the command does)

.. comp:: ``oracle/attach``
   :id: COMP_ORACLE_ATTACH

   **Owns:** Open in Terminal on the oracle's side (ADR-042 D4,
   :need:`DEC_ADR_042_I5`): its key, the row's own key with ``|attach``
   after it (``action_key``, ``parse_key``, ``job_row``: the row, so one
   action per row at a time); whether a row offers it (``offer``: its
   current host alive and carrying ``attach``); the step (``derive``): from
   a fresh read, ``invariant oracle attach <host id>`` in the project's
   root, as a ``chainview.Derived``, or why not; and ``invariant oracle
   attach``'s lookup (``find``): the live window a session id or name, or a
   host id, names across the registered projects, a ``Window``
   (``patterns.rst#domain.value-object``), the refusal naming a window that
   cannot be attached, or nothing. Pure

   **Never does:** Run or write anything; import ``hosts/``; open a window
   or ask tmux; word what the panel says

.. comp:: ``oracle/startsession``
   :id: COMP_ORACLE_STARTSESSION

   **Owns:** what ``invariant oracle start-session`` decides before it launches
   (IDEA_030, ADR-009 D16): the name, the facts shown and the refusals, kept
   apart from the launch so the panel's confirm sheet and the dashboard show
   the same facts from the same functions. The ``Starter`` carries the
   person's model text to ``prepare`` and the prepared answer's ``model``
   back to ``again``, and names no model itself (:need:`DEC_ADR_030_D6`); the
   same for the effort level, ``prepare``'s sixth argument and the answer's
   ``effort`` (:need:`DEC_ADR_039_D4`, :need:`DEC_ADR_039_I1`). What the
   ``assess`` document says of a project's windows: ``open_windows``,
   ``find_started`` and, since BUG_201, ``job_window``, whether one job's
   window is open, beside it, gone or unknown (:need:`DEC_ADR_038_D18`), and
   ``holding_window``, the open window that holds an idle chain, by name
   (:need:`DEC_ADR_038_D21`).

   **Never does:** launch a host; the CLI injects the launcher from
   ``hosts/claude_code_launch``.

.. comp:: ``oracle/chain``
   :id: COMP_ORACLE_CHAIN

   **Owns:** what runs next in a project (:need:`ADR-027 <DEC_ADR_027>` D3,
   :need:`DEC_ADR_027_D12`): ``decide``, pure over the queue, the ready
   backlog items, ``oracle.chain``, the live sessions and windows, a pause and
   a clock, returning ``start`` (``auto`` or ``propose``), ``wait``,
   ``paused`` or ``idle`` with every reason; ``rank`` (tier, priority,
   natural id); ``in_hours``; and the read-only gatherers ``ready_items`` (the
   item machines' ``ready`` states) and ``live_sessions`` (the session rows
   of one project of the ``assess`` document).

   Increment 2 (:need:`DEC_ADR_027_D15` to :need:`DEC_ADR_027_D20`):
   ``decide`` also takes the resume time, the day's starts and the machine's
   live chains against the caps, and carries the queue's ``propose`` entries
   as ``proposals``; ``read_inputs`` reads one project's queue, ready items
   and settings for ``oracle next``, ``oracle chain start`` and the step
   alike; ``session_end`` reads an ended session's record through an inert
   store; ``render_prompt``, ``label_for``, ``by_hand`` and ``on_failure``
   (ruling 9: triage and one retry, a failed triage pauses; withdrawn by
   ADR-038 increment 1).

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D18`): ``session_end``
   reads the session's ``brief`` and answers ``partial`` for a teardown with
   no account or no carrier; ``session_brief`` reads the account itself.

   Since ADR-027 increment 7 (ruling 22, :need:`DEC_ADR_027_D63`,
   :need:`DEC_ADR_027_D65`, :need:`DEC_ADR_027_D69`): ``decide`` takes the
   work items' standing (``read_inputs`` reads it through
   ``core/queue.item_standings``), passes over a queued entry whose wait is
   unmet, and carries ``waiting`` and ``stranded`` (an entry whose wait can
   never finish) on the verdict; ``by_hand`` skips a waiting entry too.

   Since ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D73`):
   ``work_free``, whether a session was set aside before any work (abandoned,
   or still, in the machine's initial state, with no worktree, branch, plan
   or files), read from the record alone through an inert store, which the
   chain step asks of an ``abandoned`` end.

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_D4`,
   :need:`DEC_ADR_038_I1`): ``successor``, the pure choice of what a finished
   session hands over to: its continuation, else the first runnable entry
   ``_candidate`` names, withheld by the user's pause, the weekly-usage hold,
   a daily or machine cap that is set, or a set ``hours`` window that is
   closed; ``decide`` skips a cap that is null. ``on_failure`` and the
   triage prompt are gone (ruling 5).

   Since ADR-042 increment 1 (:need:`DEC_ADR_042_D2`): ``ChainSettings``
   carries ``kill_after``, the seconds the hand-over's end waits after its
   SIGTERM before it forces the finished window's ``claude``, and
   ``failover``, the further entries a failed hand-over tries
   (:need:`DEC_ADR_042_D10`).

   Since ADR-038 ruling 14 (BUG_195, :need:`DEC_ADR_038_D11` to
   :need:`DEC_ADR_038_D14`): ``walk``, the one walk of the queued entries in
   rank that ``decide``, ``successor`` and ``by_hand`` share (a ``Walk``
   value: the entry chosen, the entries skipped above it and why, the hold,
   the entry a dependency is started for). An entry held by a loop
   (``core/queue.held_by``) ends it: the verdict ``held``, carrying ``hold``;
   a wait only lower entries can meet chooses its first runnable dependency
   out of rank (``core/queue.needs_of``), carried as ``out_of_rank``; each skip
   is a reason and, on the candidate, a ``note`` that ``render_prompt`` ends
   the first prompt with; ``out_of_rank_warning`` words ``session start``'s
   warning. Since BUG_196 (:need:`DEC_ADR_038_D15`) ``read_inputs`` reads
   the work items' standing when an open entry waits, a started one
   included: settled, it may be queued again with its waits.

   **Never does:** start anything, write the queue or the backlog, or import
   ``hosts/``; ``oracle/chainstep`` acts on its verdict.

.. comp:: ``oracle/chainstep``
   :id: COMP_ORACLE_CHAINSTEP

   **Owns:** the watcher's chain step (:need:`ADR-027 <DEC_ADR_027>`
   increment 2, ruling 9, :need:`DEC_ADR_027_D13` to :need:`DEC_ADR_027_D23`):
   following each project's chained start to its end, the report pause,
   deciding and reserving under ``locks/chain.lock``, the launch outside the
   lock, a failure's triage and its one retry, the proposal, cap and pause
   notices and their delivery; the chain ledger ``oracle/chain.json``
   (``pause``, ``resume``, ``status``, ``limits``); ``ChainHands``, the shape
   of what the CLI injects; ``start_now``, a user's start.

   Increment 2b (rulings 10 to 13, :need:`DEC_ADR_027_D24` to
   :need:`DEC_ADR_027_D30`): the weekly-usage hold judged once a tick through
   the injected ``usage`` reader, said once per hold, and ``greenlight``; a
   chained session's stall on ``current.stall``, its one nudge typed outside
   the lock through ``ChainHands.nudge``, the "still stalled" notice, and
   ``stall_action`` (Continue, Retry, Close); the ledger's ``released``
   sessions, which no longer hold their project.

   Ruling 21 (IDEA_062, :need:`DEC_ADR_027_D53` to :need:`DEC_ADR_027_D61`):
   the landed window of a start that ended done, on ``landed``: asked through
   ``ChainHands.nudge`` once quiet (``chain.ask_line``), its answer recorded
   by ``consent``, closed through ``ChainHands.close`` on consent and
   released, else one notice; ``landed_action`` (Close, Leave open); a window
   the user typed in since the teardown, told from the attention record's
   ``prompts``, is never asked or closed; ended ones in ``landings``.

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D18`): a ``partial`` end
   fails the entry through ``ChainHands.fail`` with a triage and no retry, and
   the landed window is still followed; a ``left`` account marks the entry
   done with a reason naming its carriers, read through the ``brief`` seam.

   Since ADR-027 increment 7, amended by ruling 24 (:need:`DEC_ADR_027_D78`):
   each ``stranded`` entry of a verdict is marked failed through
   ``ChainHands.strand``, with one notice; the done reason naming carriers is ``core/queue``'s
   ``carried_reason``.

   Since ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D73` to
   :need:`DEC_ADR_027_D76`): an ``abandoned`` end whose session was
   work-free (its ``work_free`` seam) is a yield: it puts the entry back at its
   place through ``ChainHands.requeue``, which takes a position, records the
   start ``yielded``, releases the session and says so quietly, with no
   triage; ``yield_start``, the user's yield of a work-free chained start
   (its ``work_free`` seam, the window closed through the hands, the entry
   requeued at a position); ``drop_done``, the ledger's side of a started
   entry the user closed done; Retry requeues at 1.

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_D1`,
   :need:`DEC_ADR_038_I1`): a failure marks its entry failed through
   ``ChainHands.fail`` and notifies, queuing no triage or retry and pausing
   nothing (ruling 5); the ledger's side of a finished session's hand-over,
   under the same lock: ``session_start`` (the finished session's own start
   followed to its end, then the successor reserved with ``by: session``, or
   a continuation's window renewed on the start it continues),
   ``session_launched``, ``session_bound`` and ``session_failed``; each
   start's ``by``; the landing outcomes ``withheld``, ``unbound`` and
   ``asked`` keep a landed window, holding nothing.

   Since ADR-038 increment 2 (:need:`DEC_ADR_038_D7` to
   :need:`DEC_ADR_038_D10`, :need:`DEC_ADR_038_I2`): the step starts nothing,
   pauses nothing and nudges nothing. The auto start, the report pause, the
   stall's nudge and ``stall_action``, ruling 21's ask with ``consent`` and
   ``landed_action``, the timer failures and the step's caps are withdrawn. It
   lets go a start no launcher owns (its entry requeued), keeps a landed
   window that did not end itself, types the waiting window's line once per
   runnable entry and the health check into a long-running session through
   ``ChainHands.nudge`` under the tab's typist lock, notifies the user on a
   stuck or missing answer, and reopens a crashed chained window once per
   host session through ``ChainHands.resume``. ``start_now`` is refused
   while the project has a live chained window.

   Since ADR-037 increment 7 (:need:`DEC_ADR_037_D26`): ``ChainHands.start``
   and ``ChainHands.resume`` carry the entry's id (the reserved start's,
   kept on ``_Reopen`` for a crash), so the CLI launches the window on the
   entry's model; the step never reads or names a model.

   Since ADR-038 ruling 14 (BUG_195, :need:`DEC_ADR_038_D13`): a ``held``
   verdict on an idle project is said once per loop, one notice with a sound,
   remembered in the project's ``loop_said`` until no loop holds the chain;
   the done reason a carried landing writes is ``core/queue.carried_reason``'s
   (:need:`DEC_ADR_027_D80`).

   Since BUG_196 (:need:`DEC_ADR_038_D15`): ``settled_inputs``, what the
   hand-over chooses over: the project's inputs, its queue as it will be
   once the finished session's own start is followed to its end by the rules
   ``session_start`` applies in the claim, run over a copy of the ledger and
   a queue in memory. It writes nothing, takes no lock and owes no notice.

   Since ADR-038 ruling 15 (BUG_201, :need:`DEC_ADR_038_D17` to
   :need:`DEC_ADR_038_D22`): a followed job whose window is gone, however it
   ended, is retrieved: three tries further apart each time, renewed by a
   window that lasted half an hour or by ``oracle chain resume``, each after a
   second look through ``ChainHands.look``. What cannot be retrieved is kept
   as ``current.lost`` and said once; ``standing``, a project's chain in one
   word (the CLI adds the reason), and ``lost_jobs``, the lost jobs nothing will reopen,
   are read by the CLI, the watcher and the phone's chain read. A ``started``
   entry nobody follows is settled by its session's record. What differs by
   who made a start is read from ``oracle/startpolicy``. It ends no window,
   fails no entry for a lost window and pauses nothing. Since ADR-046
   increment 4 (:need:`DEC_ADR_046_D8`, :need:`DEC_ADR_046_I4`): the ledger is
   version 2, its ``current`` and ``landed`` lists, a version 1 ledger read as
   lists; every start is followed, bound, reopened, settled, let go, failed,
   yielded and landed on its own, the function told which one. ``standing`` is
   the project's word, ``start_standing`` a start's, ``tally`` both with a count;
   ``to_yield`` finds the start a yield is about. Nothing starts while one is
   followed. Since
   ruling 16 (:need:`DEC_ADR_038_D21`) it starts the next work of a chain idle
   for ten minutes, chosen by ``chain.successor`` and reserved ``by: oracle``
   after a fresh look, tries a start that does not come up once more, then
   fails its entry and goes on, up to ``1 + oracle.chain.failover`` in a row.

   **Never does:** write a project's record (the CLI's ``ChainHands`` do,
   through ``domains/queue``); open a window itself; type into or close one
   itself (the hands do); import ``hosts/``; replace a ledger it cannot read.

.. comp:: ``oracle/startpolicy``
   :id: COMP_ORACLE_STARTPOLICY

   **Owns:** what follows from who made a chained start
   (:need:`DEC_ADR_038_D21`): ``StartPolicy``, a *Value Object*
   (``patterns.rst#domain.value-object``), and ``STARTERS``, its one table,
   an entry each for the user, a finished session and the oracle; ``policy_of``,
   a start's entry, the cautious default for a starter it does not know; the
   starters' names in the ledger's ``by`` and the reasons a start did not come
   up, which the table is keyed by.

   **Never does:** read the ledger, a clock or a setting; act on a start
   (``oracle/chainstep`` does).

.. comp:: ``oracle/reaper``
   :id: COMP_ORACLE_REAPER

   **Owns:** the watcher's reaper (ADR-042 increment 6,
   :need:`DEC_ADR_042_D5`, :need:`DEC_ADR_042_I6`): which live Claude in a
   tmux session invariant named is a candidate, read from the tick's
   ``assess`` document (an idle orphan host whose ``previous_session`` names
   an ended session, its pid vouched for, its ``attach`` an ``invariant-``
   session the ``ReapWindows`` port still names); ``read_ending``, what the
   ended session's record says (ended, abandoned, its final landing, its
   heartbeat, ``oracle.chain.end_window``, ``oracle.chain.kill_after``,
   whether a queue entry names it), read through an inert store; ``judge``,
   the pure verdict, which ends a torn-down session's window only where the
   project's own end of a window would end it, an abandoned session's
   whatever ``end_window`` says (ADR-042 ruling 10), and keeps every window
   a ruling or a doubt keeps; the two ports
   the CLI injects (``patterns.rst#enterprise.dependency-injection``),
   ``ReapWindows`` (``attachable()``, ``close(name)``) and ``WindowEnder``
   (``end(window, prompts, force_after)``); the values ``Window`` and
   ``Ending`` (``patterns.rst#domain.value-object``); the one audit line per
   window it asked to end, through the ``audit`` it is handed; and
   ``RETRY_SECONDS``, the rest before a window is asked again.

   **Never does:** import ``hosts/``; read a tmux session or a process other
   than through its ports; end a window a live session lists, one the person
   typed into after its session ended or was abandoned, the waiting window,
   a torn-down session's window an ``oracle.chain.end_window`` setting or
   ``--keep-open`` keeps, or one whose record is gone or cannot be read;
   end the tmux session before its Claude has
   ended; write a project's record or the chain ledger.

.. comp:: ``oracle/chainview``
   :id: COMP_ORACLE_CHAINVIEW

   **Owns:** the chain as the phone reads it (:need:`ADR-027 <DEC_ADR_027>`
   increment 3, rulings 14 to 16, :need:`DEC_ADR_027_D31` to
   :need:`DEC_ADR_027_D37`): ``ChainReader``, one read of the chain ledger
   (``chainstep.read_ledger``, without its lock), each registered project's
   queue (its path found again once a minute) and the weekly-usage hold
   through the injected ``usage`` reader; each project's status and the
   actions it offers now; the action keys
   (``<project>|chain:<action>[:<entry or item>]``) and ``derive``, the
   ``invariant`` argv, folder and facts an offered action runs with. Since
   ADR-031 increment 4 (:need:`DEC_ADR_031_I4`), each project's kept-window
   count, its chained starts today and its sessions started today, counted
   by the ``sessions`` reader the CLI injects (the count of
   ``oracle chain status``), and a landing's ``outcome``. Since ADR-027
   increment 7 (:need:`DEC_ADR_027_D70`), each entry's unmet ``waits_on``,
   judged by ``core/queue.waiting`` over the ``standings`` reader (read only
   when some entry waits), and no Remove offered on an entry another waits
   on. Since ADR-042 increment 3 (BUG_191, :need:`DEC_ADR_042_D11`), a
   chain that follows nothing and is not paused offers ``start`` on its first
   runnable queued entry (no proposal, waiting on nothing), the step
   ``oracle chain start <project> --entry``. Since ADR-027 ruling 25 and
   ADR-038 ruling 14 (:need:`DEC_ADR_027_D81`, :need:`DEC_ADR_038_D12`,
   :need:`DEC_ADR_038_D13`): each project's ``loops`` and whether one holds
   its chain (``hold``), each entry's ``loop``, ``held`` and ``needs`` (the
   dependency its wait would start), all judged under the project's own
   ``oracle.chain`` settings through the injected ``settings`` reader
   (``chain.read_settings``, read again once a minute while an entry
   waits); the status ``loop_held`` while a loop holds a chain that runs
   nothing; and ``first_runnable`` stopping at an entry held by a loop and
   offering a waiting entry's dependency. Since ADR-043 increment 5
   (:need:`DEC_ADR_043_D9`, :need:`DEC_ADR_043_I5`): a proposal's three
   actions whatever the chain does, ``accept`` on a queued entry of the
   ``propose`` mode (``queue accept --if-queued-at``), ``dismiss`` on a
   proposed entry no queued entry waits on (``queue remove --if-queued-at``)
   and ``add_item`` on a backlog proposal (``queue add``), each proposal
   carrying its entry's ``mode``; ``derive`` builds each action's argv from a
   table, one entry per action, and the facts its sheet shows from a second
   one. Since ADR-038 ruling 15
   (:need:`DEC_ADR_038_D21`, :need:`DEC_ADR_038_D22`): the statuses
   ``reopening`` and ``stuck`` for a followed job with no window, by whether
   a try is due, and, for an idle chain, ``starting_soon`` while its ten
   minutes run, ``window_held`` while an open window holds it,
   ``limit_held`` while hours or a cap the user set do, and ``not_running``
   once its starts did not come up;
   ``current`` carries ``lost`` and its ``tries``; ``renew``, which runs
   ``oracle chain resume``, is offered in Pause's place once the job's three
   tries are spent, and for no other reason. Since ADR-046 increment 4
   (:need:`DEC_ADR_046_I4`): ``current`` and ``landed`` are lists, each start
   with its own ``standing`` and its session's ``row``, by which the panel files it.

   **Never does:** write anything; run or launch anything; import ``hosts/``;
   offer an action D29's or D25's verbs would refuse.

.. comp:: ``oracle/usage``
   :id: COMP_ORACLE_USAGE

   **Owns:** the plan's usage as a host-neutral fact (:need:`ADR-027
   <DEC_ADR_027>` ruling 10, :need:`DEC_ADR_027_D24`, :need:`DEC_ADR_027_D25`):
   ``PlanUsage``, its file ``<oracle home>/oracle/usage.json``
   (``record_usage``, ``read_usage``), ``weekly_max`` from the user config,
   and the pure ``hold``: missing, stale or without a weekly figure holds as
   ``unknown`` until a greenlight, at or over the cap as ``over``.

   **Never does:** parse a host's output (``hosts/claude_code_usage`` does,
   the CLI joins them), start or hold anything itself.


``adapters/``
~~~~~~~~~~~~~

An adapter supplies ecosystem knowledge the manifest should not have to spell
out: how to build, how to test a single unit, how to test SEVERAL, how to read
a coverage number, what that coverage run was even pointed at, how to tell a
real failure from a tooling failure. Adapters are selected in the manifest and
may be stacked; ``generic`` is the always-present fallback that executes literal
commands from the manifest and parses nothing.

Stacking means the same thing on both halves of the engine. Classification
asks every declared adapter, and the first with an opinion answers. A run
goes to ONE ecosystem: the primary for a whole-suite run, or the ecosystem
whose adapter claims a scoped run's selectors (``owns_selector``). That
ecosystem's command runs it and that adapter reads it. The flat ``commands.*``
are the primary's, and each further ecosystem has its own block (ADR-013).

``source_areas(root, tracked)`` (ADR-016 D2) names a project's source areas,
the directories an architecture doc should name, for the docs assessment.
The base answer is the directories one level below each ``measured_scope``
root holding a file ``source_files`` accepts; with no scope, the top-level
directories holding such a file among ``tracked``, the tracked files the
caller hands in. Python overrides it with the subpackages of each top
package (the measured roots that are packages, else the packages under
``src/`` and the root), falling back to the base. Dart and Flutter override it
with the layout pub gives a package (ADR-041 D8, :need:`DEC_ADR_041_I4`): the
subdirectories of ``lib/src/`` of the root package and of each member its
``pubspec.yaml``'s ``workspace:`` list names, or a package's ``lib`` where its
``lib/src`` holds none, so a ``test`` or ``tool`` folder is never an area. A
directory whose name starts with a dot is never an area, and ``None`` means
"cannot tell", which the assessment reports as a gap; a ``pubspec.yaml`` that
cannot be read answers it.

"How to read a coverage number" is the layer's quietest duty and the one whose
failures travel furthest, because everything downstream of it behaves correctly
on whatever picture it supplies. The Xcode adapter's row parser matched a
literal ``.swift``, so an Objective-C file ``xccov`` had genuinely measured arrived
at ``coverage.meets_floor`` looking exactly like a file no run had touched — the
rule then correctly refused to relax over a compiled kind, and the gate blocked
with no test anyone could write to clear it (BUG_041). The extensions it
accepts are now read from the same ``_COMPILED_SUFFIXES`` table the kind question
uses, so the two cannot drift; note that the asymmetry inverts between them. For
the kind question, a suffix wrongly listed would RELAX a gate, so the table is
conservative. For the row pattern, a suffix wrongly listed matches nothing while
one omitted drops a real measurement — so the parser takes the whole table.

``test_scope_of`` is the newest of those questions: given the tokens that follow
the project's own test or coverage template in a shell call, is that the whole
suite? It is asked by ``sweep.no_full_run``, and only ``"full"`` fires the rule, so
an adapter claims it only on positive evidence and answers ``None`` for anything
it cannot read (ADR-010 D5).

``selector_for`` is its sibling for one failing test: given an identity
``failing_test_ids`` read and the project's ``commands.test_one`` template, what
fills ``{selector}`` so the template runs that test and no other? The base
quotes the identity as one shell word. An adapter whose runner selects a test
by a pattern builds the pattern exactly, and answers ``None`` for a template it
cannot see the runner of, since a selector shaped for one tool and handed to a
script selects nothing (ADR-041 D9).

``join_selectors`` carries the layer's
usual asymmetry. Whether several test selectors are a space-separated list of
positional arguments or a repeated FLAG is a fact about the tool the manifest's
``commands.test_one`` template invokes, and the template is a project's to
rewrite — so an adapter with no confident answer returns ``None``, the domain
refuses the request, and the caller runs them one at a time. Guessing would
build a well-formed command against the wrong scope, which is the exact defect
the question exists to close: a repeated ``--selector`` used to keep only the
last, and report a healthy green for a scope nobody asked for (BUG_031).

``lexical_mask`` answers the guidelines domain's question about a file's text
(ADR-012 D4): the same text, the same lines and columns, with every region
outside ``code``, ``comments`` or ``strings`` blanked, so a ``pattern`` rule reads only
the region it names and reports a match where it sits. It is answered per
file, by the adapter whose ecosystem the file belongs to. Every other adapter
answers ``None``, and so does the owner for a file it cannot read to the end.
Stacking is the classification rule: the first adapter with an answer wins. A
file nobody can mask has no mask. It is never matched as raw text, because
that would widen what the rule reads without anyone seeing it.
``references(path, relative, root)`` answers the ``imports`` engine's question:
which project files does this file import? The answer is one ``Reference`` per
import, holding the target as a project-relative file, the line number and the
line's text, which a finding's fingerprint is taken from (ADR-012 D6). An
import of a standard-library or platform module is not reported. An import of
a third-party package is reported in ``Reference``'s external form, its
``package`` named and its ``target`` empty (ADR-033 D20,
:need:`DEC_ADR_033_I2`); it is outside the ``boundary`` kind except for a
derived plug-in rule whose check names that package. ``None`` means the
adapter cannot answer for the file. The base answers ``None``, and stacking is
the same rule again: the first adapter with an answer wins
(``core/rules._references``, which ``guidelines.mechanical_clean`` and the
baseline's writer hand to ``core/findings``).

``can_import(relative)`` is what the stack asks when no adapter answered
(BUG_188, :need:`DEC_ADR_012_B188`): can a file of this kind bring in another
file's code? ``True`` for a source file of the adapter's (``source_suffixes``)
and for a kind it names in ``importing_files``; ``False`` for a kind named in
``importless_files``, which cannot; ``None`` for a kind it does not know. One
``True`` settles it: the file could carry a reference nobody read, so it is
unanswerable and a boundary rule fails rather than passes. A source file its
own adapter cannot read or resolve is therefore never excused. With no
``True``, one ``False`` means the file has no references, an empty answer, and
a boundary rule passes it. A kind nobody knows stays unanswerable.

The kinds are file-name globs, matched whatever their case, and each is named:

+-------------------+--------------------------------+---------------------------------+
| Adapter           | ``importless_files``           | ``importing_files``             |
+===================+================================+=================================+
| every adapter     | JSON (``*.json``), raster      | none                            |
| (the base)        | images, audio, video and fonts |                                 |
|                   | (``IMPORTLESS_FILES``)         |                                 |
+-------------------+--------------------------------+---------------------------------+
| ``dart``,         | the base's, and ``*.arb``,     | none                            |
| ``flutter``       | ``pubspec.yaml``,              |                                 |
|                   | ``l10n.yaml``, ``README.md``,  |                                 |
|                   | ``CHANGELOG.md``, ``LICENSE``  |                                 |
+-------------------+--------------------------------+---------------------------------+
| ``node``          | the base's                     | the JSON its tools load code    |
|                   |                                | through: ``package.json``,      |
|                   |                                | ``tsconfig*.json``,             |
|                   |                                | ``jsconfig*.json``,             |
|                   |                                | ``*.config.json``,              |
|                   |                                | ``.*rc.json``                   |
+-------------------+--------------------------------+---------------------------------+

YAML, SVG, CSS, HTML, Markdown and shell are on no list as kinds, because each
can bring in another file; :need:`DEC_ADR_012_B188` gives the reason for each.

``guideline_engines`` is what an adapter offers the guidelines domain, a subset
of ``mask``, ``imports`` and ``markers``. ``guidelines.ruleset_valid`` refuses a pattern rule
reading anything but ``any`` unless a configured adapter offers ``mask``, an
``imports`` ``boundary`` rule unless one offers ``imports`` (DN-A14), and a
``pattern`` rule on the ``markers`` engine unless one offers ``markers``
(ADR-041 D7, :need:`DEC_ADR_041_I6`), so a ruleset
cannot ask for a reading the project's adapters cannot give. The refusal names
the alternatives: judgement, or the ``fitness`` boundary engine (ADR-032 D3,
:need:`DEC_ADR_032_I5`), which no adapter answers: it reads the pipeline's
recorded test runs, so any ecosystem, Swift included, can name its own
layering test as a rule's evidence.

Which adapters mask and read imports, and how:

+-----------------+-----------------------+-----------------------------+--------------------------+
| Adapter         | ``guideline_engines`` | Mask and                    | ``references``           |
|                 |                       | ``executable_text``         |                          |
+=================+=======================+=============================+==========================+
| ``python``      | ``mask``, ``imports`` | Through ``tokenize``, for   | Through ``ast``, for     |
|                 |                       | ``.py``. An f-string or     | ``.py``. Every import    |
|                 |                       | t-string is one string      | statement counts, at any |
|                 |                       | region, replacement fields  | depth. A relative import |
|                 |                       | included, on every          | resolves by the file's   |
|                 |                       | interpreter from 3.10, so a | package. An absolute one |
|                 |                       | verdict never depends on    | resolves against the     |
|                 |                       | which interpreter ran.      | first ancestor of the    |
|                 |                       |                             | file with no             |
|                 |                       |                             | ``__init__.py``, then    |
|                 |                       |                             | the project root, and is |
|                 |                       |                             | the project's when its   |
|                 |                       |                             | first segment is a       |
|                 |                       |                             | module, a package, or a  |
|                 |                       |                             | directory holding Python |
|                 |                       |                             | there.                   |
|                 |                       |                             | ``from pkg import name`` |
|                 |                       |                             | is the submodule's file  |
|                 |                       |                             | when ``name`` is one,    |
|                 |                       |                             | else the package's       |
|                 |                       |                             | ``__init__.py``. A       |
|                 |                       |                             | project import that does |
|                 |                       |                             | not resolve, and a       |
|                 |                       |                             | syntax error, make the   |
|                 |                       |                             | file unanswerable.       |
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``swift_xcode`` | ``mask``              | One region reader           | ``None``. A Swift        |
|                 |                       | (``_swift_regions``) for    | module's layers are      |
|                 |                       | ``.swift``, consumed by the | folder-to-type           |
|                 |                       | comment-and-string blanker, | references, which need a |
|                 |                       | the coverage reducer and    | symbol index (ADR-012    |
|                 |                       | the mask. Known limits: a   | ruling 3).               |
|                 |                       | raw string's ``#"…"#``      |                          |
|                 |                       | delimiter and a quote       |                          |
|                 |                       | inside a ``\( )``           |                          |
|                 |                       | interpolation are read as   |                          |
|                 |                       | ordinary quotes.            |                          |
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``node``        | ``imports``           | ``None``. A node mask is    | Through                  |
|                 |                       | IDEA_038's other half.      | ``adapters/node_imports``|
|                 |                       |                             | for ``.ts``, ``.tsx``,   |
|                 |                       |                             | ``.js``, ``.jsx``: one   |
|                 |                       |                             | lexer (comments, quotes, |
|                 |                       |                             | templates, regular       |
|                 |                       |                             | expressions, JSX), then  |
|                 |                       |                             | every static ``import``, |
|                 |                       |                             | ``export ... from``,     |
|                 |                       |                             | ``require`` and          |
|                 |                       |                             | ``import()`` of a string |
|                 |                       |                             | literal. Relative        |
|                 |                       |                             | specifiers resolve from  |
|                 |                       |                             | the file, others through |
|                 |                       |                             | the nearest              |
|                 |                       |                             | ``tsconfig.json``'s      |
|                 |                       |                             | ``paths`` and            |
|                 |                       |                             | ``baseUrl``, with        |
|                 |                       |                             | TypeScript's extension   |
|                 |                       |                             | and ``index`` rules. A   |
|                 |                       |                             | bare specifier nothing   |
|                 |                       |                             | resolves is outside the  |
|                 |                       |                             | project; a relative one  |
|                 |                       |                             | or an alias that         |
|                 |                       |                             | resolves nowhere, and a  |
|                 |                       |                             | file the lexer cannot    |
|                 |                       |                             | finish, make the file    |
|                 |                       |                             | unanswerable             |
|                 |                       |                             | (:need:`DEC_ADR_032_I5`).|
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``generic``,    | none                  | ``None``. ``sphinx`` reads  | ``None``.                |
| ``sphinx``      |                       | ``conf.py`` only for its    |                          |
|                 |                       | own settings.               |                          |
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``dart``,       | ``mask``, ``imports``,| One region reader           | Through                  |
| ``flutter``     | ``markers``           | (``_dart_regions``) for     | ``adapters/dart_imports``|
|                 |                       | ``.dart``, consumed by the  | for ``.dart``: the       |
|                 |                       | mask, ``executable_text``   | ``import``, ``export``   |
|                 |                       | and the declaration reader  | and ``part`` directives  |
|                 |                       | behind                      | before the first         |
|                 |                       | ``carries_executable_code`` | declaration, every URI   |
|                 |                       | (ADR-019 D6). Comments      | of a conditional import  |
|                 |                       | nest; strings are single,   | included. ``package:``   |
|                 |                       | double or triple, raw or    | names a project package  |
|                 |                       | not. ``$name`` is part of   | by its ``pubspec.yaml``  |
|                 |                       | its string, and ``${ }`` is | name and resolves into   |
|                 |                       | code, read recursively to a | its ``lib/``; relative   |
|                 |                       | bounded depth. A file it    | URIs from the file.      |
|                 |                       | cannot finish answers       | ``dart:`` and other      |
|                 |                       | ``None``                    | packages are outside the |
|                 |                       | (:need:`DEC_ADR_041_I4`).   | project; a project       |
|                 |                       | ``markers`` reads the       | target that is no file   |
|                 |                       | masks, and an               | makes the file           |
|                 |                       | ``analysis_options.yaml``   | unanswerable             |
|                 |                       | as YAML                     | (:need:`DEC_ADR_032_I5`).|
|                 |                       | (:need:`DEC_ADR_041_I6`).   |                          |
+-----------------+-----------------------+-----------------------------+--------------------------+

Both questions take text, and text is what decodes as UTF-8. A file that does
not decode is not text: the caller asks no adapter about it, so it gets no
mask and no reduction, and nothing is relaxed. The comment-only exclusion
already reads the working copy that way; the pattern evaluator
(``core/findings``) reads every file it masks that way, and names each file it
set aside as not text.

The ``swift_xcode`` adapter exists first because the originating project needs
it, and because it carries the most instructive ecosystem traps — a build tool
whose exit codes can silently drop whole test suites, and a destination
argument whose convenient form resolves to the wrong thing.

The ``dart`` and ``flutter`` adapters (ADR-019) are one class family:
``FlutterAdapter`` subclasses ``DartAdapter`` and changes only its default
commands (``flutter test`` for ``dart test``) and its detection (a ``pubspec.yaml``
with an ``sdk: flutter`` dependency, else ``dart``). Their coverage run writes
lcov into the per-run result-bundle directory, which the pipeline clears
before each run, so a run that wrote no report cannot be read as the last
one; ``parse_coverage`` reads lcov records and ``<path> <cells> <pct>%`` summary
rows alike, anchored on ``.dart``, keeping a file's lower figure when it is
read twice. ``read_run`` reads only the console, because the bundle holds the
report and no test counts.

The ``sphinx`` adapter (ADR-015 D1, built in ADR-018 increment 2; manifest.md,
"Adapters") is the first whose coverage is not applicable, and it brought
three questions to the base: ``coverage_applicable`` with ``coverage_reason``
and ``claims(relative, root)``, which ``core/rules``' ``coverage.meets_floor``
asks to answer N/A by name for the files an adapter without coverage claims
(``_coverage_not_applicable``), before it asks for any measurement;
``annotate(result, root)``, asked by ``domains/pipeline`` and ``domains/sweep``
after ``read_run``, because a run's adapter cannot otherwise see the project's
files, and what it adds is a note, never a hazard; and ``init_settings(root)``,
which ``init`` asks for the settings a static default cannot know, placing a
secondary ecosystem's commands under its own key. Its detection skips the
docs project's source directory (ADR-018 D3), so a project whose only Sphinx
tree is its docs project is not a ``sphinx`` ecosystem. It reads ``conf.py``
through ``ast``, never by running it. It offers no guideline engine, so in the
table above it is with ``node`` and ``generic``.

Detection is one question per adapter, and one more the registry asks of
them together (:need:`DEC_ADR_015_B118`, BUG_118). An ecosystem whose marker
is only a packaging file, Python's ``pyproject.toml`` or ``setup.py``, sets
``yields_to_held_content``; the base's ``yields_to(root, others)`` then walks
the project for its source files (``source_suffixes``, never inside the docs
project, a dot directory, ``__pycache__``, ``node_modules`` or a virtual
environment) and yields when there is at least one and another detected
adapter ``holds`` every one. ``detect()`` drops each adapter that yields. The
sphinx adapter ``holds`` its content trees, ``conf.py`` and ``_ext/``
included, so a documentation repository whose only Python is its Sphinx
tree is ``sphinx`` alone, and a Python package beside a root ``conf.py``
stays ``python`` with ``sphinx`` stacked. The arrows are unchanged: the
registry already holds every adapter, and no adapter names another.

Elements
^^^^^^^^

.. comp:: ``adapters/base``
   :id: COMP_ADAPTERS_BASE

   **Owns:** the adapter interface every ecosystem implements (detection,
   default commands, ``read_run``, ``parse_coverage``, ``hazards``,
   ``source_areas``, ``mask``, ``references``, ``can_import``, ``claims``,
   ``annotate``,
   ``init_settings``; ``holds`` and ``yields_to``, how an ecosystem detected
   only by a packaging file gives way to another ecosystem's content tree that
   holds all its source, asked by the registry's ``detect``,
   :need:`DEC_ADR_015_B118`; ``source_suffixes``, the one list a source file is told
   by, which ``source_files`` filters on and ``source_globs`` spells as the
   globs the starter's default rules apply to, ADR-032 D4; ``test_globs``,
   its sibling, the globs relative to a plug-in's root its ``is_test_file``
   convention names, which fill the plugins block's kit ``tests`` part,
   ADR-033 D6, :need:`DEC_ADR_033_I1`; ``Reference`` and its external form,
   ``Reference.external``, a package the file imports from outside the
   project, ADR-033 D20, :need:`DEC_ADR_033_I2`; whether a kind of file can
   import at all (``can_import``), read from two lists of file-name globs an
   adapter extends as data, ``importless_files``, which starts from the kinds
   no ecosystem's code imports through (``IMPORTLESS_FILES``), and
   ``importing_files``, BUG_188, :need:`DEC_ADR_012_B188`; ``lint_findings``, the
   findings a lint run printed, each a ``LintFinding`` value object ``{path,
   line, code, message}``, ``None`` where the adapter cannot read them, and
   ``placed_findings``, the one placing of a printed path against the
   project, ADR-041 D5, :need:`DEC_ADR_041_I2`, through ``placed_path``, the
   one placing of a printed path, which Dart's failing tests share;
   ``selector_for``, the ``{selector}`` that re-runs one failing-test identity
   through a ``commands.test_one`` template, the identity quoted as one shell
   word unless an adapter knows its runner better, ADR-041 D9,
   :need:`DEC_ADR_041_I5`; ``Hazard.command``, a regex over the resolved
   command beside ``detect`` over the output, and ``command_reading``, the
   one reading of a run's resolved command every run site asks: the hazards
   whose ``command`` matches and ``command_hazards``, a ``CommandReading``
   value object of live hazards and notes, the base claiming nothing,
   ADR-041 D6, :need:`DEC_ADR_041_I6`; ``markers``, the suppressions,
   coverage ignores and golden rewrites a file holds, each a ``Marker``
   value object ``{kind, name, line}``, ``None`` where the adapter cannot read
   them, and ``is_generated``, a file its ecosystem's generator wrote, ADR-041
   D7, :need:`DEC_ADR_041_I6`), and ``generic``,
   the always-present fallback that
   executes the manifest's literal commands and parses nothing.

   **Never does:** gate a transition; a hazard annotates a result, and a rule
   decides.

.. comp:: ``adapters/python``
   :id: COMP_ADAPTERS_PYTHON

   **Owns:** Python's commands, its pytest run and coverage readings, its
   subpackage source areas, and the ``mask`` and ``imports`` guideline engines
   (``tokenize`` and ``ast``), an import outside both the project and the
   standard library reported as an external reference by its first segment
   (:need:`DEC_ADR_033_I2`); ruff's findings, in its full and concise
   formats, read from a lint run's output (``lint_findings``:
   ``adapters/python_lint`` reads every line ruff prints on the standard
   output, :need:`DEC_ADR_041_I2`). Its detection is a packaging file, so it yields
   (``yields_to_held_content``) when another detected ecosystem holds every
   ``.py`` file the project has (:need:`DEC_ADR_015_B118`).

   **Never does:** run a tool found only on ``PATH`` when the manifest names
   one.

.. comp:: ``adapters/swift_xcode``
   :id: COMP_ADAPTERS_SWIFT_XCODE

   **Owns:** Swift and Xcode's commands, its result-bundle readings, the
   hazards of a build tool whose success can drop whole suites, run-time
   destination discovery, and the ``mask`` engine.

   **Never does:** use a name-based destination.

.. comp:: ``adapters/node``
   :id: COMP_ADAPTERS_NODE

   **Owns:** Node and TypeScript's commands and run readings, a secondary
   ecosystem's block (``commands.node.*``, ADR-013), and the ``imports``
   engine for ``.ts``, ``.tsx``, ``.js`` and ``.jsx`` (ADR-032 increment 5,
   :need:`DEC_ADR_032_I5`): ``adapters/node_imports`` lexes a file, reads its
   ``import``, ``export ... from``, ``require`` and ``import()`` specifiers,
   and resolves them through relative paths and the nearest
   ``tsconfig.json``'s ``paths`` and ``baseUrl``; a bare specifier nothing
   resolves is an external reference to its package (``@scope/name`` for a
   scoped one), never a Node builtin (:need:`DEC_ADR_033_I2`); and which JSON
   its tools load code through, so that it is not taken for data
   (``importing_files``, :need:`DEC_ADR_012_B188`).

   **Never does:** mask (IDEA_038); read ``node_modules`` or a package's
   ``exports``: a specifier that resolves only there is outside the project.

.. comp:: ``adapters/sphinx``
   :id: COMP_ADAPTERS_SPHINX

   **Owns:** a project whose own content is a Sphinx project (ADR-015 D1): its
   detection, which skips the docs project's source directory as the engine
   resolved it and handed it in (``docs_srcdir``, ADR-020 D8), never a fixed
   ``docs/``; the content folders it looks in (``HOMES``), which ``init``
   refuses for a new project's docs project; its strict linkcheck test, the
   reading of a Sphinx run (``diagnostics``), coverage declared not
   applicable by name, and what a ``conf.py`` says as literals
   (``conf_facts``: its extensions, the settings that narrow a strict build,
   and each ``directive`` of a literal ``needs_types``, which ``init`` names
   to a hand-built sphinx-needs project, BUG_128); whether a ``conf.py``'s
   literal ``exclude_patterns`` keep a folder out of its build
   (``conf_excludes``, ADR-020 D8), which ``store migrate --to repo`` asks
   of a content ``conf.py`` above the docs project, ``None`` when it cannot
   be told; which files its content trees hold (``holds``: ``conf.py``,
   documents, ``_static/``, ``_templates/`` and ``_ext/`` of a root tree,
   everything under any other, never the docs project's), which decides
   whether a packaging-file ecosystem yields to it
   (:need:`DEC_ADR_015_B118`).

   **Never does:** run ``conf.py``; it reads it through ``ast``.

.. comp:: ``adapters/dart``
   :id: COMP_ADAPTERS_DART

   **Owns:** the ``dart`` and ``flutter`` ecosystems (ADR-019): detection from
   ``pubspec.yaml``, the two runners' default commands, the ``package:test``
   reporter's counts and lcov coverage, and the ``imports`` engine for
   ``.dart`` (ADR-032 increment 5, :need:`DEC_ADR_032_I5`):
   ``adapters/dart_imports`` reads the ``import``, ``export`` and ``part``
   directives and resolves ``package:`` URIs through the project's own
   ``pubspec.yaml`` names into their ``lib/``, and relative URIs from the
   file; any other ``package:`` name is an external reference to that
   package (:need:`DEC_ADR_033_I2`); the package files that cannot import
   (``importless_files``: ARB, ``pubspec.yaml``, ``l10n.yaml`` and pub's
   documents, :need:`DEC_ADR_012_B188`); and the findings ``dart analyze`` and
   ``flutter analyze`` print, either format read by both adapters
   (``lint_findings``: ``adapters/dart_lint`` reads every line the analyzer
   prints on the standard output, :need:`DEC_ADR_041_I2`); the one reader of
   Dart's comments and strings (``_dart_regions``: nested comments, raw and
   triple strings, ``${ }`` interpolation read as code to a bounded depth),
   which the ``mask`` engine, ``executable_text`` and the declaration reader
   behind ``carries_executable_code`` all consume, so they cannot disagree;
   and its source areas, the ``lib/src/`` subdirectories of the root package
   and of each pub-workspace member (ADR-041 D8, :need:`DEC_ADR_041_I4`); a
   red run's failing tests, read from the reporter's ``Failing tests:`` list
   as ``<project-relative path>::<full name>``, each re-run alone through an
   anchored, escaped ``--name`` selector built only for a ``test_one`` led by
   ``dart test`` or ``flutter test``, and a ``dart test`` run's scope read from
   its narrowing and non-narrowing arguments (ADR-041 D9,
   :need:`DEC_ADR_041_I5`); the ``markers`` engine for ``.dart`` and
   ``analysis_options.yaml`` (``adapters/dart_markers``, ADR-041 D7,
   :need:`DEC_ADR_041_I6`): ``// ignore:`` and ``// ignore_for_file:`` names,
   ``coverage:ignore-*`` comments and ``autoUpdateGoldenFiles = true`` read
   through the region reader's masks, an options file's silenced lints and
   analyzer excludes read as YAML, and a build_runner header naming a
   generated file; and, for ``flutter`` only, the hazards read from a
   resolved command (ADR-041 D6, :need:`DEC_ADR_041_I6`):
   ``flutter_test.update_goldens``, a regex over the command, and
   ``flutter.no_explicit_device`` from its shell words (``command_hazards``),
   a command led by neither ``flutter`` nor ``dart`` noted "cannot tell
   whether a device is named".

   **Never does:** answer a mask, an executable text or a reduction for a file
   that is not ``.dart`` or that its reader cannot finish (``None``, which
   relaxes nothing); read ``.dart_tool/package_config.json`` or the pub cache:
   a package the project does not hold is outside it; select a test by
   ``--plain-name``, which matches a substring.


``hosts/``
~~~~~~~~~~

A host adapter translates between an agent host's extension points and the
CLI. For Claude Code that means hook payload parsing, the hook JSON response
shape (``permissionDecision``, ``additionalContext``), agent and command file
installation, and ``settings.json`` wiring.

``hosts/`` own hook *transport* — payload parsing, response shape, settings
wiring. A normalised payload dict travels upward, and ``cli/`` and ``core/rules``
read documented keys from it; no layer above ``hosts/`` knows the hook
*protocol*. The keys are the contract, and they are listed in exactly one
place — ``core.rules.NORMALISED_PAYLOAD_KEYS`` — so that this document and the
host adapters cannot drift apart about what a host owes the engine.

This rule replaces a stronger one, "Nothing above ``hosts/`` is aware of hook
schemas", which the code had already departed from. ``Context.session_for_payload``
reads ``tool_input.file_path`` and ``RuleContext`` reads ``tool_name``, ``tool_input``
and ``target_path``; all are above ``hosts/``. The departure was deliberate and a
shipped fix depends on it — BUG_010's fix (faa4de0) attributes a hook's
evidence to the right project *by the path the call itself names*, which is
only available from the payload. ADR-011 extends the same reading across
projects: a call whose path lies in another project's live session worktree
is handled in that project. The CLI decides that (``Context.for_payload``)
before the host adapter sees the call. The adapter learns only that a call
was ``unplaced``, which it says out loud and records nowhere. It never resolves
a second manifest itself. Leaving the old sentence standing meant the
authoritative map stated a rule a reader enforcing it would have used to
"correct" a working fix by reverting it (BUG_022). What a host adapter owes is
now an explicit normalisation obligation rather than an implied one, which is
what a second agent host would need in order to be written at all. The
restatement is recorded as ADR-003 D4.

The arrow runs the other way too, and one case makes it load-bearing. When a
host adapter DECIDES something a rule will later re-decide, the question has to
be asked through the rule's own helper rather than reimplemented next to it.
``_post_tool_use`` needs to know whether a ``Read`` it is about to discard would
have been evidence for ``docs.read_architecture``, so it calls
``core.rules.is_architecture_doc`` — the same function the gate matches with.
Two local answers to "is this an architecture doc" is exactly the disjointness
BUG_046 was: two steps preferring opposite spellings of one file, with a
``block`` gate closed against every read the track could perform in between.

The same direction carries the guidelines at an edit (ADR-012 ruling 9, D7,
A3 increment 8 and A5 increment 3). After an edit tool's call lands,
``_post_tool_use`` asks the engine two things about the edited file:
``core.rules.edit_advisory``, what it adds at the landing gate
``guidelines.mechanical_clean`` (its new pattern and boundary findings, with
the baseline ratchet applied, never a cochange), and
``core.rules.edit_guidelines``, the judgement rules whose statements it
carries (the A5 rulings D4 and D5: the current state's phases, the file
under ``applies_to`` and not set aside by a path exception, on every matching
edit, off when ``guidelines.injection.on_edit`` is false).
``core.guidelines.render_edit`` writes both as one response, findings first:
one line per finding (rule id, severity, ``path:line``, the matched line, the
fix), then one line per statement, under one cap,
``guidelines.injection.max_lines``, with one last line counting what was left
out and naming ``invariant check guidelines.mechanical_clean``, ``invariant guidelines show --phase R --files <path>``, or both (D6). The adapter only
wraps the lines as ``additionalContext``. It is never a ``permissionDecision``.
The rule context is passed as a builder, built at most once, that the engine
calls only when a ruleset is configured, so a project without one pays
nothing. An edit outside the session's tree, a file no guideline covers and a
clean file with no judgement rule are silent; a file nobody could answer for,
a ruleset or baseline that does not load (one line, whichever half finds it),
and an exception inside either projection are one short line; an exception in
the adapter's own step is silence. None of it can fail the call, which has
already happened. A subagent's edits reach the same hook, so this is the
layer subagents get until A6 renders the agents (the A5 ruling D9).

The turn index travels the same direction (ADR-012 D7, A5 increment 2).
``build_context`` asks ``core.rules.turn_guidelines`` and has
``core.guidelines.render_turn_index`` write the answer, so the adapter only
indents it; the rule context is built from the session and pipeline the
projection already holds, and only once a ruleset is configured. See
"Injecting state instead of rules" below.

The contract has been widened once since, deliberately and for the same class
of reason. ``agent_type`` — the acting agent, which Claude Code stamps on every
hook payload including a subagent's own — was added because a subagent that
creates its own session and pipeline dispatches *before* either exists, so the
design agent that created a pipeline could never be evidence for it (BUG_028).
No layering rule could recover that; only a fact the host already knows and
now hands upward. A host that cannot say who is acting omits the key.

The same key now names who submitted a judgement verdict (ADR-012 DN-12, A4
increment 8), with no further widening. The verdict is recorded by the CLI
child of a shell call, which sees no payload. Each accepted submission
therefore puts one random token on its records and prints it.
``_stamp_verdict_agent`` runs in ``PostToolUse`` for a verdict command whose
payload carries ``agent_type``. It reads the token out of ``tool_response``
inside ``hosts/`` (``_response_text``, shared with the session claim) and places
the session with ``_actor_session``. It then passes the agent to
``PipelineDomain.stamp_verdict_agent`` as an opaque string, through the CLI's
``Context`` as ``record_agent_run`` is reached. The stamp is set once and never
overwrites. Audit only: no rule reads it.

It was widened a third time by one key that was already read: ``tool_input.command``.
``privacy.clean`` had always found a ``git commit`` in it, and ``sweep.no_full_run``
reads it to find a full run of the configured suite made through the shell
rather than through ``pipeline test`` (ADR-010 D5);
``session.no_machine_wide_kill`` reads it too (:need:`DEC_ADR_042_D13`).
``sweep.no_full_run`` never parses the command more confidently than the ecosystem adapter can: only a definite
``"full"`` from ``test_scope_of`` fires it.

It was widened a second time by two keys (IDEA_020). ``tool_input.subagent_type``
is which agent a dispatch names: ``agents.gated_dispatch_has_pipeline`` warns at
PreToolUse before a design or review agent is dispatched with no pipeline
running. It is a rule so a project can retune it, so it reads the payload
through the contract. ``tool_input.prompt`` was already read above ``hosts/``
(``Context.resolution_for_payload`` finds the worktree a dispatch's brief names)
and the list had not said so. The same change moved ``AGENT_TOOLS`` and the
``dispatched_agent`` reader into ``core/rules``, beside ``EDIT_TOOLS``, by the rule
in the previous paragraph: the PostToolUse recording and the PreToolUse
warning ask one question, so the host imports the rule's answer.

Installed assets have one format and one judgement. ``hosts/assets`` owns the
managed file: its frontmatter as the host reads it, the provenance marker,
the digest, loadability per kind, and ``classify``, the only answer to how an
installed copy diverges from what is shipped (current, edited locally,
installed from an older version, absent, unreadable, and for an agent tier hint
moved; the marker is the body's own witness, BUG_106). ``ClaudeCodeHost.plan_assets`` is the one plan
over it, per target: ``doctor``'s currency rows, ``assets install``, ``agents install``, ``init``, ``uninstall --remove-assets`` and, through ``agent_copies``,
``agents.rendered_current`` all read it, and only an edited copy is withheld
from a write. The asset commands reach the host
through the manifest's ``host.kind``, and a kind with no adapter is refused by
name (ADR-012, "As built: A6 increment 1"; cli.md, "A managed file the
operator has edited").

A library agent is not shipped in this host's format. Its source is
host-neutral (``core/agents``), and ``render_agent`` is this host's rendering of
it: ``CAPABILITY_TOOLS`` maps each capability to tools, ``TOOL_ORDER`` fixes the
``tools:`` line, the anchors are dropped, and a ``host.tier_map`` value becomes a
``model`` line (ADR-012, "As built: A7 increment 2"). ``HOST_VOCABULARY``, the tool names
plus the question tool, is what a test lints the neutral sources for, so this
host's words stay out of them (ADR-012, "As built: A6 increment 2").

A project amends a library agent with an overlay rather than an edited copy
(ADR-012, "As built: A6 increment 3"). The plan installs what
``agents.library`` lists and never touches ``agents.local``. For each agent it
reads the overlay ``agents.overlays`` names, refusing a path outside the
project, exempt from isolation or naming no file, has ``core/agents.merge``
apply it, scans the merged text, and renders that. Every refusal is raised
while the plan is built, so nothing is written. The marker records three
digests: the source's, the overlay's and the body's own, the witness the
classifier reads. A stale copy's install names which input moved, the
library, the overlay or the renderer (``assets.changed_input``), and an edited
copy is skipped with the fix to move the edit into an overlay.

``claude_code_telemetry`` is a second, deliberately separate module for the same
host. It is a different relationship: ``claude_code`` *drives* the host through
hooks and installed assets, while this one *reads back* what the host already
wrote down — its per-project JSONL transcripts. A reader has no business in a
module about hook payload schemas, and the split keeps a change to one from
touching the other. Besides the cost samples, it reads a transcript's newest
turn from the file's tail (``last_turn``, BUG_078), which the oracle's probe
takes as a host's last activity, its subagents' transcripts included
(BUG_096; :doc:`oracle.md </architecture/oracle>`, "Last activity"). ``subagent_model`` reads the
newest model from one subagent run's file by the same tail rules, for the audit
record (ADR-012 A7.3). That one name is the only thing ``claude_code`` imports from
here, and everything about the format stays on this side of it.

``claude_code_launch`` is the third module for the same host, and the third
relationship: ``claude_code`` drives a running host, the telemetry reader reads
back what one wrote, and this one STARTS one. It turns a handoff into a
``LaunchPlan`` — the ``claude --name <slug> --remote-control <slug> "<note>"``
argv, a *launch file* that enters the main checkout and holds that whole
command, the
``exec env -u <marker> … INVARIANT_HANDOFF=<token> /bin/sh <launch file>``
line quoted with ``shlex`` (the token is set only once the note is recorded), and
the AppleScript that types that line into a new macOS Terminal window — and
``TerminalLauncher`` runs ``osascript`` on it. Claude Code has no flag for a
working directory or a window, so those two are this module's. The CLI reaches
it through one replaceable function, which is how the suite keeps every test
from opening a window (ADR-005).

**The note never rides the typed line (BUG_075).** ``do script`` TYPES the line
into the new window's tty before its shell has started line editing, and a tty
in canonical mode keeps at most ``MAX_CANON`` bytes of a line — 1024 on macOS.
A note over about 540 bytes was cut mid-quote and no ``claude`` ran. The note now
goes into the launch file: a short ``/bin/sh`` script, written by
``plan_launch`` with ``mkstemp`` (mode 0600) into ``launch_dir()`` — a directory
under the user's temporary directory, mode 0700 and proved to be the user's
own, never under the project, so the file cannot be committed. The script
removes itself, changes into the main checkout and then runs ``claude``, so
the note leaves the disk the moment the successor holds it, and it stays ONE
positional argument — the initial prompt — quoted by ``shlex`` as before.
The typed line ``exec``\ s the
launch shell, so the window's own shell is replaced and the window ends
with Claude (IDEA_035); the launch file runs ``claude`` as its child so that a
failed start (a non-zero exit up to 128 within ``LAUNCH_PAUSE_SECONDS`` of
starting) can pause for Return at the terminal before the window goes, and
exits 0 on every path that ran it. Since ADR-031 increment 6
(:need:`DEC_ADR_031_D16`), a plan given a ``TerminalTabs`` (the CLI passes
Terminal.app's) ends the launch file with the port's arm lines: the helper
names the window whose tab holds the file's tty, starts a detached settle
that closes that tab once it is empty, and the file exits, so no "[Process
completed]" tab is left whatever ended Claude; the typed line carries
``INVARIANT_TAB=self_closing`` so the closers leave that tab to it. A program reads the file, not the window's shell, so the line means the
same in zsh, bash or fish. The typed line no longer grows with the note, and
``plan_launch`` refuses one that would still exceed ``MAX_CANON`` (only a very
long launch-directory path can) rather than let the tty cut it.

**The launch file enters the checkout, not the typed line (BUG_129, ADR-005
D8).** ``do script`` types the line before the window's shell has started,
so a start-up step that reads the terminal — oh-my-zsh's update prompt
runs ``read -r -k 1`` — can eat its first characters. The line once began
``cd <main> &&``: with the ``c`` eaten, zsh ran oh-my-zsh's ``d`` (``dirs``),
which succeeds without moving, and ``claude`` started in the home
directory. The typed line now begins with ``exec`` and carries no ``cd``, so
a line missing any of ``exec`` names no command and runs nothing, and one
missing more either fails or runs the launch file, whose
``cd -- <main> || { …; exit 1; }`` decides the directory alone. A checkout
the file cannot enter prints ``LAUNCH_NO_CHECKOUT`` and exits 1 without
running ``claude``. A launch file nobody
ran is removed by the CLI when the launch fails, and any older than
``LAUNCH_FILE_TTL_SECONDS`` is swept the next time one is staged. A preview plan
(``stage=False``, for ``--dry-run`` and refusals) writes nothing, and ``by_hand``
carries the self-contained line, note inline, for a person to paste into a
shell that is already up. ``LaunchPlan`` itself refuses an argv without
``--remote-control <name>``: Remote Control is not optional.

**A launch counts only once a successor is seen alive, in the main
checkout.** Terminal accepting the script proves nothing about what the
window then runs. ``SuccessorWatch`` is
a third seam, reached through ``_handoff_successor``, and the real
``ProcessTableWatch`` reads ``ps -axo pid=,command=``: before the launch, for the
sessions of that name already running, which are never counted; after it, for
a NEW process whose argv runs ``claude`` with both ``--name <slug>`` and
``--remote-control <slug>``, within ``SUCCESSOR_TIMEOUT_SECONDS``, and still there
``SUCCESSOR_GRACE_SECONDS`` later. It then counts only where the plan asked
it to start (BUG_129): ``process_cwd`` reads its working directory, and
``same_directory`` compares it with the main checkout as files, so a link or
another spelling of the same directory still counts. One elsewhere, or one
whose directory cannot be read, raises ``SuccessorNotPlaced``, naming its
pid and place; the process is left running for its user to close
(ADR-005 D8). Without a placed successor the handoff exits non-zero, the
launch file is removed, and the closer is never reached. The suite replaces
the watch everywhere with one that finds nothing, matching a stub launcher
that starts nothing; a test about the launch that worked says so.

.. mermaid::

   sequenceDiagram
       participant CLI as cli (session handoff)
       participant L as claude_code_launch
       participant T as Terminal window
       participant C as successor claude
       CLI->>L: plan_launch(stage) writes the 0600 launch file
       CLI->>L: watch.running(slug) before the launch
       CLI->>L: launcher.launch(plan)
       L->>T: osascript do script "exec env -u … /bin/sh <file>"
       T->>C: /bin/sh <file> (in place of the tab's shell): rm the file, cd -- <main> or exit 1, run claude --name --remote-control "<note>"
       C-->>T: claude exits: a failed start (1 to 128, within 30 s) at a terminal waits for Return
       T->>T: the arm helper names the window of its tty, starts the detached settle; exit 0; the settle closes that tab once empty
       CLI->>L: watch.wait_for(slug, cwd=main) — new pid, alive after the grace, in the main checkout
       alt successor alive in the main checkout
           CLI->>L: closer.close(CLAUDE_PID) unless --keep-open
       else none, or one elsewhere or unreadable (SuccessorNotPlaced, left running)
           CLI->>L: plan.discard(), exit 1, nothing signalled
       end

The module also owns ``HOST_MARKERS``: the variables a running Claude Code
session sets for its children — ``CLAUDECODE``, the ``CLAUDE_CODE_*`` session
markers, ``CLAUDE_PID``, ``AI_AGENT``, and ``CLAUDE_EFFORT`` and ``GIT_EDITOR``,
which it exports for its own tool shells — and ``COLORTERM``, which Terminal.app
never sets. ``handoff`` runs inside a host session, so without this the successor
inherited them and started as that session's child, with transcripts off and
colour its terminal could not draw (BUG_068), its effort level pinned, and
``GIT_EDITOR=true``, which makes git skip the editor, so a ``git commit`` without
``-m`` finished silently (BUG_069). They are removed twice from one
list: ``env -u`` on the typed line, which cleans the successor even when
Terminal.app is already polluted, and the environment ``osascript`` is run with,
which keeps a Terminal.app the launch starts clean for every window opened
afterwards. The list is named rather than matched by prefix because
``CLAUDE_CODE_`` also prefixes the user's own configuration, which the new
window's login shell re-exports before the typed line runs. The typed line
also unsets ``INVARIANT_HANDOFF`` (``LAUNCH_UNSET``), before setting a token of
its own when the launch recorded a note, so a window opened from a host that
was itself handed off never claims that host's note.

The plan is shared. ``session handoff``, the oracle dashboard's terminal step,
``oracle start-session`` (ADR-009 D16) and ``session next``'s hand-over
(ADR-038, through ``start-session``'s own two steps) open their window through
one CLI function, ``_open_claude_window``, over this module's ``plan_launch``, launcher
and successor watch. The first prompt is optional, and a plan refuses an
argv that carries a permission flag (``require_default_permissions``), as it
refuses one without Remote Control: every window invariant opens runs
Claude in its default permission mode.

It also ends the host that ran the handoff, once the launch has succeeded —
that is, once the watch has seen the successor alive (IDEA_009, BUG_075). ``HostCloser`` is a second seam beside ``Launcher``, reached through
``_handoff_closer`` the way the launcher is through ``_handoff_launcher``, and the
suite replaces it everywhere, so no test signals a process. The real
``DetachedCloser`` lives in the CLI layer (``cli/host_close``), because it joins
this module's facts to the oracle's ``closehost``, which neither layer may
import from the other. It starts ``python -m invariant.cli.host_close`` in a
session of its own, holding none of the command's streams: ``ps`` on
``CLAUDE_PID`` at once, ``sleep CLOSE_DELAY_SECONDS``, ``ps`` again, and only for
the same ``claude`` (same start, same tty) ``closehost.end_then_close_tab``,
the panel Close's own SIGTERM, wait and Terminal tab close (BUG_100). The
check runs at kill time because a pid can be reused while it sleeps. The CLI checks once
too, before scheduling, so a missing or foreign pid is reported instead of
being left to fail silently. ``CLAUDE_PID`` is read as ``HOST_PID_ENV``, a constant
of its own: the same spelling is in ``HOST_MARKERS``, but there it is a value the
successor must not inherit, and here it is the process to end.

The oracle's close of a leftover host (ADR-009 D15) reuses this module's
process primitives, ``process_facts`` and ``is_claude_process_name``, for its own
check at the moment it acts, and adds two of its own: ``runs_in_terminal_app``,
which walks the parent chain for Terminal.app, and ``TerminalTabCloser``, which
runs ``TERMINAL_TAB_SCRIPT`` through ``osascript`` with the tty as the script's
argument, never as its text. It closes a Terminal tab only once Claude has
exited and only a login shell is left in it. Since BUG_100 the handoff's
closer closes the old host's tab through the same ``end_then_close_tab``
(ADR-005 D7, amended), and ``host_close.claude_code_seams`` is the one place
both get Claude Code's seams from. Since ADR-031 increment 6 that close is
the fallback for windows invariant did not launch: ``end_then_close_tab``
reads the process's ``INVARIANT_TAB`` before the signal, and a window that
closes itself is left to do so.

**Since ADR-042 increment 4 a window runs in tmux by default**
(:need:`DEC_ADR_042_D3`, :need:`DEC_ADR_042_I4`). ``hosts/tmux`` is a fourth
module for the launch, a second ``Launcher`` beside ``TerminalLauncher``
(``patterns.rst#gof.strategy``): ``TmuxLauncher`` runs the plan's own typed
line as the command of ``tmux new-session -d -s invariant-<name>``, so the
launch file, the token, the markers and the successor watch are the
Terminal launch's, and the session ends with the launch file, which ends
with Claude. The manifest's ``host.launch`` (``tmux`` or ``terminal``,
default ``tmux``) picks the launch host at the root the window opens in,
through the composition root's ``LAUNCH_HOSTS``; ``terminal`` keeps the
Terminal window and its self-closing tab. A tmux window is marked
``INVARIANT_TAB=self_closing`` with nothing armed (``plan_launch``'s
``self_closing``), and ``closehost`` reads the mark whatever owns the
window, so no closer asks Terminal about it. The tab-bound seams stay keyed
by the tty, which the process facts give a ``claude`` in a pane as in a
tab: ``TmuxTyper`` and ``TmuxReader`` (``patterns.rst#gof.chain-of-responsibility``)
find the tty among the panes of the sessions named ``invariant-`` and
address that pane (``send-keys``, ``capture-pane``), and hand any other tty
to Terminal's typer and reader behind them. Typing into a tmux pane needs no
Apple Events permission. ``tmux`` runs through one injected runner, so the
suite asserts its argv and never starts it. Since increment 7
(:need:`DEC_ADR_042_I7`) ``doctor`` and ``init`` ask the launch host's entry
for the program it needs (``LaunchHost.program``): ``hosts/tmux``'s
``TmuxProgram`` finds ``tmux`` and its version, and installs it through
``hosts/homebrew``'s ``Homebrew``, which the CLI hands it; ``terminal``
needs none. Since increment 5 (:need:`DEC_ADR_042_I5`) such a window is
opened at the Mac on demand: ``TmuxPanes`` answers the scan's
``WindowProbe`` (which live window runs in an ``invariant-`` session, by its
tty), and ``invariant oracle attach`` has ``tmux.attach`` open a Terminal
window running ``tmux attach-session -t =<name>`` through
``terminal_tabs.open_window``, which the CLI hands it. Closing that window
detaches the client; nothing signals Claude.

The telemetry reader is also the library's only dependency on another program's **undocumented**
format, and that shapes the code: every field access tolerates absence, an
unparseable record is skipped rather than fatal, and the file is a cache keyed
on a content fingerprint. A format change degrades a report and never breaks a
session.

Narrowing those transcripts to one project is where that format bites hardest.
The host names a project directory after the path it ran in, with separators
replaced — a **lossy** mangling, in which ``<root>/app/v2`` and ``<root>/app-v2``
are one string. A worktree of the project must be counted and an unrelated
sibling checkout must not, so the reader resolves the ambiguity with evidence
rather than with the name: the filesystem for paths below the project, and
``core/git`` for the worktrees placed beside it. Both are downward reads for a
fact only they hold, the same shape as ``core/ → adapters/`` above.

**The narrowing runs in both directions, and the origin is resolved upward
first.** A session worktree is a *place the project is being worked on*, not a
project, so its report is the project's: ``ClaudeCodeTranscripts.roots()``
resolves the origin up to the repository's main checkout before narrowing.
Without that, an origin inside a worktree narrowed to the worktree — whose
mangled name is *longer* than the parent's — so the parent's transcripts failed
the prefix test and nothing above the worktree was visible at all. Since the
methodology mandates that a session run isolated, per-state attribution had
effectively never functioned under the only workflow the library permits
(BUG_017). Resolving upward hands the narrowing the main checkout's prefix,
which is the input the main-checkout case always got, so a sibling checkout
stays excluded by the same evidence (BUG_015).

One asymmetry survives deliberately. A torn-down worktree placed by the default
sibling convention (``<root>-wt-<id>``) loses its attribution permanently: the
path is gone, git no longer lists it, and its single-dash name is not the
hidden-directory spelling the naming heuristic recognises. A torn-down worktree
under the hidden worktrees directory stays attributed. That is evidence-honest
rather than a second defect — the alternative is admitting a name no evidence
supports, which is how BUG_015 happened.

Elements
^^^^^^^^

.. comp:: ``hosts/claude_code``
   :id: COMP_HOSTS_CLAUDE_CODE

   **Owns:** the hook protocol of Claude Code: payload parsing into
   ``core.rules.NORMALISED_PAYLOAD_KEYS``, the response shape, the settings
   wiring where ``records.hooks`` says, installing the agents, commands and
   skills with their overlays where ``records.agents`` says, and rendering a
   ``local`` install into a session worktree (``render_into``). In a store
   project (ADR-014 D5, increment 4b): asking the session domain for the
   on-access grant before the pre-tool-use rules run, recording a store doc
   read with its lease and unit, saying a read of another project's store
   was recorded nowhere, and the turn context's docs-lock lines. For a move
   between homes (ADR-014 D12, increment 7a): the committed wiring a project
   carries (``committed_wiring``), and taking it out of a tree for a commit,
   an agent edited since kept and named (``remove_committed``); and back
   (increment 7b): the local wiring's paths in their committed form
   (``local_wiring``), that form written in a session worktree with each
   file edited since the local install carried as edited
   (``commit_local``), and the local install's settings entries, exclude
   lines and receipt retired once its files are committed, the files kept
   (``retire_local``). The commit trailers it asks agents to append, as
   ``core/privacy`` declarations (``ATTRIBUTION_TRAILERS``, ADR-024 D1).
   Where a subagent's call did its work, for an actor row
   (``_actor_places``): the path it names, else for a shell call the
   directories ``core/shell`` reads its commands running in (ADR-025 D1).
   The host's model defaults, ``WINDOW_MODEL`` and ``FORBIDDEN_MODELS``, and
   their resolution over ``host.window_model`` and ``host.forbidden_models``
   (``window_model``, ``forbidden_models``, :need:`DEC_ADR_030_D2`); the
   refusal, at ``PreToolUse`` and before the rules, of a dispatch whose asked
   model the list forbids (``_forbidden_dispatch``, :need:`DEC_ADR_030_D7`).
   The host's effort defaults, ``WINDOW_EFFORT`` and ``TIER_EFFORT``, beside
   ``WINDOW_MODEL``, and their resolution over ``host.window_effort`` and
   ``host.tier_effort`` (``window_effort``, ``tier_effort``); each tiered
   agent's level as an ``effort`` line in its render (``TierHint.effort``),
   a level the host does not know refusing the render; and ``doctor``'s
   ``effort levels`` row (:need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_D4`,
   :need:`DEC_ADR_039_I1`).
   The host's model line defaults, ``MODEL_LADDER`` (lowest first) and
   ``SIGNED_MINIMUM_MODEL``, which the user config's ``signing.model_ladder``
   and ``signing.minimum_model`` replace (:need:`DEC_ADR_037_D22`); the CLI
   reads them through ``host_model_line``.
   The landing's carrier (:need:`DEC_ADR_031_D5`, :need:`DEC_ADR_031_I1`):
   from ``PostToolUse`` of a shell call that ran ``session teardown``, the
   work that carried it, ``task`` with the call's ``agent_id`` (the key its
   background ledger entry was opened under) or ``main``, written through
   ``domains/session`` (``_record_landing_carrier``). From the same call, a
   ``task`` carrier's ``background-started`` (``agent``), so the attention
   ledger holds it and its hand-back after the landing is not the person's
   prompt (BUG_189, :need:`DEC_ADR_042_D1`); the call's form is one helper
   both read (``_teardown_carrier``), and ``PostToolUse``'s launch evidence
   is the ``_LAUNCH_READERS`` sequence (the host's asynchronous launch, then
   the carrier). The window's bind from ``PostToolUse`` of ``session start``
   or ``session resume``: the id read from the JSON document, else only the
   last line that is the command's own result (``session <id> (<name>)
   registered|resumed``, anchored, ``_bind_claimed_session_id``); a bind the
   domain refuses is told to the window as the hook's context, with the
   command that binds it (BUG_192, :need:`DEC_ADR_042_D7`).
   Reading a prompt for the attention record: a task-notification
   (``background-done``), an agent's hand-back naming its sender
   (``handed-back``, :need:`DEC_ADR_007_B164`), else the person's prompt;
   the readers are the ``_PROMPT_READERS`` sequence. Background work an
   event's evidence says ended outside a turn of its own
   (``background-ended``, :need:`DEC_ADR_007_B166`), left beside the
   event's signal as ``ended``: the task a ``TaskStop`` stopped, and, from
   the transcript's tail at ``PreToolUse``, ``PostToolUse`` and ``Stop``, a
   task-notification Claude Code absorbed into a running turn; the readers
   are the ``_ENDED_READERS`` sequence. Which waits a ``Notification``'s
   wait does not replace: a permission notice keeps a ``question``, since
   Claude Code puts the ``AskUserQuestion`` dialog up through its permission
   prompt (``AttentionSignal.keeps``, :need:`DEC_ADR_007_B176`). That a
   conversation began or was resumed (``host-started``, from
   ``SessionStart``), which the sidecar writes only to a record that says it
   ended (BUG_201, :need:`DEC_ADR_038_D17`).

   **Never does:** decide a rule, or grant a unit; it asks the engine through
   the CLI and its helpers.

.. comp:: ``hosts/claude_code_telemetry``
   :id: COMP_HOSTS_CLAUDE_CODE_TELEMETRY

   **Owns:** reading back what Claude Code recorded of what a session spent
   (ADR-002), as a ``SampleSource`` for ``core/stats``, and the subagent model
   the audit reads.

   Increment 2b of ADR-027 (:need:`DEC_ADR_027_D27`): how a host's last turn
   ended, when it ended on a failed request (``turn_end``, ``turn_ends``): the
   ``error`` code, and for a usage limit its ``quotaLimits`` window and reset,
   read from the same remembered tail as the activity.

   ``scan_tail`` and ``parse_timestamp`` are public since ADR-029 increment 1:
   ``claude_code_talk`` reads a window's conversation on the same tail rules
   (:need:`DEC_ADR_029_D16`).

   **Never does:** drive the host or parse a hook payload.

.. comp:: ``hosts/claude_code_talk``
   :id: COMP_HOSTS_CLAUDE_CODE_TALK
   :part_of: COMP_HOSTS_CLAUDE_CODE

   **Owns:** ``SessionTalk`` for Claude Code (:need:`DEC_ADR_029_D4`).
   Increment 1: ``ClaudeCodeTalk.conversation``, a live window's recent
   turns with text, read backwards from its transcript through
   ``claude_code_telemetry``'s tail reader, capped as ADR-009 D17 says, and
   stopped at the first shape it does not know (:need:`DEC_ADR_029_D16`);
   which ``user`` entries are Claude Code's own (:need:`DEC_ADR_029_D15`); the
   transcript found by host id and kept in memory against its size and time
   (:need:`DEC_ADR_029_D17`). Increment 2: each tool call as one line
   (``tool_line``, :need:`DEC_ADR_029_D20`), and the read that goes on to
   Claude's newest text (:need:`DEC_ADR_029_D19`).

   **Never does:** import the oracle; write anything; read a shape it does
   not know as anything but ``Unreadable``.

.. comp:: ``hosts/claude_code_usage``
   :id: COMP_HOSTS_CLAUDE_CODE_USAGE
   :part_of: COMP_HOSTS_CLAUDE_CODE

   **Owns:** Claude Code's status line as the source of the plan's usage
   (:need:`ADR-027 <DEC_ADR_027>` ruling 10, :need:`DEC_ADR_027_D24`):
   ``reading_from_statusline`` (``rate_limits.seven_day`` and ``five_hour``
   into the host-neutral fact), ``statusline_text`` (``week 41% · 5h 12%``)
   and ``install_statusline``, the opt-in, which never replaces an existing
   ``statusLine``.

   **Never does:** import the oracle or write the reading; the CLI records it.

.. comp:: ``hosts/claude_code_wiring``
   :id: COMP_HOSTS_CLAUDE_CODE_WIRING
   :part_of: COMP_HOSTS_CLAUDE_CODE

   **Owns:** where Claude Code is wired in one project (ADR-014 D11, ADR-020
   D9): ``wiring_plan(root, location)`` for ``repo`` (``settings.json``,
   committed) and ``local`` (``settings.local.json``, every path in the
   clone's ``.git/info/exclude``, the store's main checkout in
   ``permissions.additionalDirectories``); the install receipt,
   ``<state root>/host/claude_code/installed.json``, that makes uninstall an
   exact inverse; and the drift ``doctor``'s ``host wiring`` row reports.

   **Never does:** write outside the project and its git directory, edit the
   shared ``.gitignore``, or install anything at user level.

.. comp:: ``hosts/claude_code_launch``
   :id: COMP_HOSTS_CLAUDE_CODE_LAUNCH

   **Owns:** starting a new Claude Code session, the one place the library
   spawns a host (ADR-005): the launch file, which enters the main checkout
   itself (ADR-005 D8), the claim token, the Terminal window, the successor
   watch, which counts a successor only in the main checkout, and the probe
   and seams the CLI injects into the oracle; since ADR-027 increment 2b the
   ``TerminalTyper`` that types a stalled chained session's one "continue"
   into its tab, never into a tab where only a shell runs. Every plan's
   ``--model`` and the refusal of a model ``claude`` would misread or the
   forbidden list holds (``require_allowed_model``, :need:`DEC_ADR_030_D6`);
   the CLI resolves which model (``_window_model``). The host's effort levels,
   lowest first (``EFFORT_LEVELS``, the values ``claude --effort`` takes),
   every plan's ``--effort`` after ``--model``, and the refusal of a level
   the host does not know (``require_known_effort``); the CLI resolves which
   level (``_window_effort``, :need:`DEC_ADR_039_D4`, :need:`DEC_ADR_039_I1`). Since ADR-031 increment 6
   (:need:`DEC_ADR_031_D16`, :need:`DEC_ADR_031_I6`), a plan given a
   ``TerminalTabs`` writes its ``arm_lines`` at the end of the launch file and
   sets ``INVARIANT_TAB=self_closing`` on the typed line (a ``HOST_MARKERS``
   name, so no other window inherits it); the launch file pauses only for a
   failed start (``LAUNCH_PAUSE_SECONDS``). Since ADR-042 increment 4
   (:need:`DEC_ADR_042_I4`), ``plan_launch``'s ``self_closing`` marks the
   typed line ``INVARIANT_TAB=self_closing`` with no arm lines, for a window
   whose host ends it with the launch file (a tmux session); the
   ``Launcher`` port has a second implementation, ``hosts/tmux``'s. Since
   BUG_202 (:need:`DEC_ADR_042_D12`), the launch file's path holds no user id
   and no word: the folder (``launch_dir``, ``user_folder``) is sixteen
   capital letters derived from the user id, the file eight random ones; and
   the sweep of both that folder and the ``invariant-handoff-<uid>`` folder of
   earlier versions beside it.

   **Never does:** decide whether a session may hand off; ``domains/session``
   does.

.. comp:: ``hosts/tmux``
   :id: COMP_HOSTS_TMUX

   **Owns:** the tmux launch host (ADR-042 increment 4,
   :need:`DEC_ADR_042_D3`, :need:`DEC_ADR_042_I4`): ``TmuxLauncher``, the
   ``Launcher`` that runs a plan's typed line as the command of ``tmux
   new-session -d -s invariant-<name> -x COLUMNS -y ROWS -c <cwd>``, run
   without ``LAUNCH_UNSET``, and its refusals (no ``tmux`` on ``PATH``, naming
   ``brew install tmux``, :need:`DEC_ADR_042_D6`; a session tmux would not
   start); ``session_name``, the ``invariant-`` prefix that marks a session
   as invariant's own (ruling 4) and the characters tmux takes in a name;
   ``TmuxPanes``, a tty found among the panes of those sessions (``tmux
   list-panes -a``), a ``Pane`` or none: one read query the two links
   share, which stores nothing (since increment 5 also the adapter of the
   scan's ``WindowProbe``, below); ``TmuxTyper``
   and ``TmuxReader``, the typer and reader of such a pane (``send-keys``,
   its text's trailing ``;`` escaped by ``literal``, ``capture-pane``), each
   a link of a chain (``patterns.rst#gof.chain-of-responsibility``) that
   hands any other tty to the one behind it; ``Tmux``, the one runner every
   ``tmux`` call goes through (``patterns.rst#gof.facade``: finding
   ``tmux`` on ``PATH``, the environment less ``LAUNCH_UNSET`` and the
   timeout behind one call, ``tmux <args>``), injected, its answer a ``Ran``
   (``patterns.rst#domain.value-object``, as is ``Pane``); ``where``, the
   words a start prints for where its window runs. Since ADR-042 increment
   7 (:need:`DEC_ADR_042_D6`, :need:`DEC_ADR_042_I7`): ``Tmux.version``,
   ``tmux -V``'s line; and ``TmuxProgram`` (``patterns.rst#gof.adapter``),
   the program the tmux launch host needs, as ``doctor``'s probe and
   ``init``'s install ask after it (the ``ProgramProbe`` and
   ``ProgramInstall`` roles ``cli/onboarding`` owns): ``tmux`` found
   through the ``Tmux`` runner, a ``(path, version)`` pair or none; the
   fix line ``brew install tmux`` (``INSTALL_FIX``), the question ``Install
   tmux with Homebrew now?`` and the manual step for a machine without
   Homebrew; the install itself through the Homebrew facade it is handed.
   Since ADR-042 increment 5 (:need:`DEC_ADR_042_D4`,
   :need:`DEC_ADR_042_I5`): ``TmuxPanes.attachable``, each live pane's tty
   to its ``invariant-`` session, which makes ``TmuxPanes`` the adapter
   (``patterns.rst#gof.adapter``) of the scan's ``WindowProbe``;
   ``TmuxPanes.named``, one of those sessions by its name or its launch
   name; and ``attach``, which refuses a name not ``invariant-``, checks the
   session exists (``has-session -t =<name>``) and has the opener it is
   handed run ``exec env -u TMUX <tmux> attach-session -t =<name>`` in a new
   Terminal window. Since ADR-042 increment 6 (:need:`DEC_ADR_042_D5`,
   :need:`DEC_ADR_042_I6`): ``TmuxSessions`` (``patterns.rst#gof.adapter``),
   the reaper's ``ReapWindows`` over ``TmuxPanes`` and the ``Tmux`` runner:
   ``attachable`` as ``TmuxPanes`` answers it, and ``close``, which ends one
   session named ``invariant-`` by its exact name (``kill-session -t
   =<name>``), answering whether one was ended.

   **Never does:** import the oracle or the CLI; touch a tmux session not
   named ``invariant-``; end a session but when the reaper asks
   (``TmuxSessions.close``), or signal a process; import ``hosts/terminal_tabs`` (the
   CLI hands its opener in); decide
   which launch host a project uses (the CLI reads ``host.launch``); import
   ``hosts/homebrew`` (the CLI hands it in); ask the person anything.

.. comp:: ``hosts/homebrew``
   :id: COMP_HOSTS_HOMEBREW

   **Owns:** Homebrew, as ``init`` installs a program a launch host needs
   with it (ADR-042 increment 7, :need:`DEC_ADR_042_D6`,
   :need:`DEC_ADR_042_I7`): ``Homebrew`` (``patterns.rst#gof.facade``),
   ``brew`` found on ``PATH`` (``path``) and ``brew install <formula>`` run
   with the terminal's own output, uncaptured and with no timeout, answering
   its exit code (``install``); ``run`` and ``which`` injected, the suite's
   seam.

   **Never does:** import the oracle, the CLI or another host module; ask
   the person; run ``brew`` for anything but an install the person said yes
   to.

.. comp:: ``hosts/terminal_tabs``
   :id: COMP_HOSTS_TERMINAL_TABS

   **Owns:** the terminal-app port (ADR-031 increment 6,
   :need:`DEC_ADR_031_D16`, :need:`DEC_ADR_031_I6`): ``TerminalTabs``
   (``patterns.rst#gof.strategy``), with ``arm_lines`` (what a launch file
   runs after ``claude`` returns) and ``close`` (close the tab on a tty, the
   closers' fallback); ``TerminalAppTabs``, Terminal.app's adapter, whose
   close is ``TerminalTabCloser``; the arm helper (``python -m
   invariant.hosts.terminal_tabs arm``), which, while the launch file holds
   its tty and only for a launch file Terminal runs, asks Terminal for the
   ``id`` of the window whose tab is on that tty and starts the detached
   settle; the settle, which closes that tab only in that window, on that
   tty, with no process left; and ``self_closing``, which reads
   ``INVARIANT_TAB`` from a live process's environment. Since ADR-042
   increment 5 (:need:`DEC_ADR_042_I5`), ``open_window``: a new Terminal
   window running one line, the line an ``on run argv`` argument, never
   script text, ``osascript`` run without the host markers and bounded, a
   refusal raised with the line to run by hand.

   **Never does:** import the oracle or the CLI; close a tab by tty alone
   from a launch file; touch the person's Terminal profiles; raise into the
   launch file.

.. comp:: ``hosts/assets``
   :id: COMP_HOSTS_ASSETS

   **Owns:** the managed host assets (agents, commands, skills): their format
   and the one classifier of a managed file, hashed and drift-checked alike for
   install, ``doctor`` and ``uninstall``; an agent's rendered hint lines,
   ``model`` and ``effort``, which alone moving reads ``tier hint moved``
   (:need:`DEC_ADR_039_I1`).

   **Never does:** write an asset; ``hosts/claude_code`` plans and writes them.


``cli/``
~~~~~~~~

The entry point: the CLI is the whole API (cli.rst). Hooks are shims that call it, and every
agent is told to call it.

.. comp:: ``cli/main``
   :id: COMP_CLI_MAIN

   **Owns:** the ``invariant`` command line, every command group of :doc:`cli`,
   the one route into the engine for hooks, agents and people alike; building
   each command's context and injecting host and oracle seams into the layers
   below. It is the plugins map's composition root and presence registry
   (:need:`DEC_ADR_033_I7`): ``build_parser(without=...)`` builds the parser
   with the named top-level groups left out, which only the removal harness
   asks for; ``main`` builds every group. ``cmd_pipeline_build`` and
   ``cmd_pipeline_lint`` import the ``pipeline`` plug-in's entry only when
   they run and inject the domain's ``run_builds`` and ``run_lints`` into its
   handlers (ADR-041 D11, :need:`DEC_ADR_041_I1`, :need:`DEC_ADR_041_I2`).
   ``doctor``'s ``commands.build`` and ``commands.lint`` rows are one
   function asked by command name (``armed_command_row``). ``oracle web``
   composes the Recent reviews reader (``_oracle_review_reader``), and
   ``session merge`` records the landed commit in the session's pipeline
   (:need:`DEC_ADR_040_I3`).
   The launch hosts (:need:`DEC_ADR_042_D3`, :need:`DEC_ADR_042_I4`):
   ``LAUNCH_HOSTS``, one ``LaunchHost`` entry per value of ``host.launch``
   (``tmux``, ``terminal``), each the family a launch host makes
   (``patterns.rst#gof.abstract-factory``: the launcher, the plan's
   terminal-app port, whether the window closes itself with nothing armed,
   the words for where it runs); ``_launch_host``, the entry for a root, an
   unknown name refused naming them; ``ConfiguredLauncher``
   (``patterns.rst#gof.proxy``), the real launcher behind
   ``_handoff_launcher``, which stands in for the launcher until a plan
   names its root and then launches it with that root's;
   and the tmux typer and reader composed in front of Terminal's for the
   chain's lines (``_real_chain_typer``) and the page's talk path
   (``_real_oracle_talk``). Since ADR-042 increment 7
   (:need:`DEC_ADR_042_I7`) a ``LaunchHost`` also names the program it needs
   on this machine (``program``: ``tmux``'s ``TmuxProgram``, handed
   ``hosts/homebrew``'s ``Homebrew``; none for ``terminal``);
   ``_launch_host_named`` is the one lookup by name, an unknown name refused;
   ``_launch_program`` (a seam over ``_real_launch_program``) answers the
   program for a ``host.launch`` value, for ``doctor``'s row and ``init``'s
   offer; ``_program_install_prompter`` is the offer's prompter seam.
   Since ADR-042 increment 5 (:need:`DEC_ADR_042_I5`), ``oracle attach``:
   ``_oracle_windows`` (a seam over ``hosts/tmux``'s ``TmuxPanes``), the
   scan's ``WindowProbe`` in ``_oracle_cache`` and the lookup by name, and
   ``_oracle_attach`` (a seam over ``tmux.attach`` with
   ``terminal_tabs.open_window`` handed in). Since ADR-042 increment 6
   (:need:`DEC_ADR_042_I6`), ``_oracle_reaper`` (a seam over
   ``_real_oracle_reaper``): the watcher's reaper with ``hosts/tmux``'s
   ``TmuxSessions``, ``host_close.ReapEnder`` over ``_oracle_host_seams`` and
   ``AuditLog.record``; ``oracle watch`` prints each of its actions as a
   ``REAP`` line.

   **Never does:** hold policy of its own; a command asks a domain or a rule.

.. comp:: ``cli/conformance``
   :id: COMP_CLI_CONFORMANCE

   **Owns:** the conformance replay (ADR-012 D11): a scenario seeded into a
   fresh repository and driven through the CLI in-process, step by step.

   **Never does:** judge a scenario; ``core/conformance`` does.

.. comp:: ``cli/onboarding``
   :id: COMP_CLI_ONBOARDING

   **Owns:** ``init``'s docs offers, within the home (ADR-016 D4, ADR-020
   D4), and the all-at-once plan (ADR-016 D5); for a new project, asking
   again a location whose docs project would be a content folder (ADR-020
   D8, ``domains/docs.refused_srcdir``); the store home placed, created or
   linked and this repository's block written, or held to add by hand
   (``place_store``, ``StorePlacement``, ADR-020 D1). Since ADR-042
   increment 7 (:need:`DEC_ADR_042_D6`, :need:`DEC_ADR_042_I7`), ``init``'s
   offer of the program its launch host needs: the two roles it and
   ``doctor`` ask through, ``ProgramProbe`` (``name``, ``fix``, ``probe``)
   and ``ProgramInstall`` (the probe, ``installable``, ``install``,
   ``question``, ``manual``), each a ``typing.Protocol`` a host module
   meets without importing it, and ``Found``, the ``(path, version)`` pair a
   probe answers (``patterns.rst#domain.value-object``, a ``NamedTuple`` a
   host answers as a plain tuple); ``offer_program``, which probes and, missing
   with an installer found and a prompter given, asks, default no;
   ``install_offered``, which installs on yes after init's writes and probes
   again; and ``ProgramOffer`` (``patterns.rst#domain.value-object``), what
   came of it, with the line to say and its ``--json`` payload.

   **Never does:** write over an existing docs directory; import a host
   module or name a program, a package manager or a launch host itself.

.. comp:: ``cli/migrate``
   :id: COMP_CLI_MIGRATE

   **Owns:** ``store migrate --to store``'s sequence (ADR-014 D12, increment
   7a): the plan asked of ``core/storemigrate``, the store leg written and
   linked first, the parked ``chore``-lane session started and isolated, the
   repository leg committed on its branch, the history carried under the
   session's docs-lock grants and released, which lands the store leg; and,
   once ``session merge`` or ``session resume`` lands the repository leg, the
   committed wiring installed again as ``local`` and the move recorded
   complete (``finish``). ``--to repo``'s (increment 7b, ``to_repo``): the
   session started and isolated, the repository leg laid and committed with
   the local wiring in its committed form, the store leg removed under the
   session's docs-lock grants and released; after the merge the local
   wiring retired and the user level's link removed (``finish``).
   Whether a landing's plan page render is carried instead
   (``page_carried``, :need:`DEC_ADR_032_B173`): a whole move's landing,
   ``--to repo`` or ``--to store``, renders none, since the move carries the
   page as it stands, and the line saying so is answered here; a queue
   move's, and any other session's, renders as ever.
   ``--to store --records queue``'s (ADR-035 increment 3, ``queue_to_store``):
   the plan asked first, the data store created or added to, its privacy
   hooks installed, its ``invariant.yaml`` committed and the user level
   linked, then the parked ``chore``-lane session started, isolated and
   recorded with ``records: [queue]``, and the repository leg committed on
   its branch; the output saying the queue will live on this machine only
   where the store has no remote; ``--dry-run`` printing the plan alone.
   ADR-035 increment 4 (:need:`DEC_ADR_035_I4`): the carry at a queue
   move's merge (``carrying``, a context ``session merge`` and ``session
   resume`` hold around the fast-forward): the move's session told by its
   ``migrate`` and the marker, a records move the marker does not name
   refused; the state root's ``locks/queue.lock`` taken before git runs and
   held through the fast-forward; ``core/storemigrate.carry_queue`` asked
   with the base, the roots and how far an earlier carry went; that
   recorded on the marker (``carried``); a refusal naming the step; the
   working bytes written back when the fast-forward fails. Once
   merged, the move recorded complete with the queue's home named
   (``finish``). ``--to repo --records``
   refused naming DEC_ADR_035_D17 and IDEA_080 (``refuse_records``).

   **Never does:** roll a move back (ADR-014 ruling 8); install local wiring
   before the repository leg lands; print the binding sequence ``session
   <id> (`` for the session it parks.

.. comp:: ``cli/prompts``
   :id: COMP_CLI_PROMPTS

   **Owns:** asking at a terminal through a ``Prompter``, and the one answer to
   whether a run may ask (never under ``--dry-run`` or ``--json``).

   **Never does:** call ``input`` from a command directly.

.. comp:: ``cli/commands/configure``
   :id: COMP_CLI_CONFIGURE

   **Owns:** a questionnaire run (ADR-017 D2, D3): asking the catalogue's
   questions through a ``Prompter`` and handing the answers to
   ``core/questionnaire``'s write plan. Since increment 3
   (:need:`DEC_ADR_017_I3`): scripted answers applied as given answers, the
   ``Defaults`` prompter for a run that may not ask, ``invariant
   configure``'s run (``run``: the level, the sections, its docs offers) and
   a plan's writes through the level writers (``apply``: ``core/home`` for
   the user level, ``core/stores`` for the store's two levels and the repo
   manifest), held files collected for ``settings_by_hand``. Since
   increment 4 (:need:`DEC_ADR_017_I4`): the advanced question
   (``ask_advanced``), the review of where each answer goes and the move of
   one to another level (``review``, ``Asked.move``), questions a run leaves
   to another step said and not asked (``ask_sections``' ``skip``), and the
   ``store`` step naming the one placement (``store_step``). It is the
   ``configure`` plug-in (ADR-017 ruling 14): ``__init__`` is its entry,
   the only module ``cli/main.py`` imports, over ``asking``, ``writes`` and
   ``command``; ``init`` requires it.

   **Never does:** decide a default or a level; ``core/questionnaire`` does.
   Emit, or register its parser: the composition root does.

.. comp:: ``cli/commands/pipeline``
   :id: COMP_CLI_PIPELINE

   **Owns:** ``invariant pipeline build``'s handler (ADR-041 D1, D11,
   :need:`DEC_ADR_041_I1`) and ``invariant pipeline lint``'s (ADR-041 D5,
   :need:`DEC_ADR_041_I2`): each asks the runner it is handed for the runs,
   says why nothing ran where nothing is armed, prints one line per
   recorded run (a lint's with what its findings were read as) and answers
   the exit status. It is the ``pipeline`` plug-in: ``__init__`` is its
   entry, the only module ``cli/main.py`` imports, over ``build`` and
   ``lint``, and only inside ``cmd_pipeline_build`` and
   ``cmd_pipeline_lint``.

   **Never does:** import host code (the host names no SDK surface);
   register its parser, build a domain or emit: the composition root injects
   the runner, the reason and the output function
   (``patterns.rst#enterprise.dependency-injection``).

.. comp:: ``cli/host_close``
   :id: COMP_CLI_HOST_CLOSE

   **Owns:** ending a Claude window: the seams ``oracle close-host`` and the
   handoff's detached closer inject into ``oracle/closehost``, the
   self-closing reader among them (``terminal_tabs.self_closing``, ADR-031
   increment 6). Since ADR-031 increment 1 (:need:`DEC_ADR_031_D4`,
   :need:`DEC_ADR_031_D5`, :need:`DEC_ADR_031_I1`), the landing closer too:
   ``LandingCloser``, the strategy ``LANDING_CLOSERS`` keys by ``host.kind``
   (Claude Code's, which accepts ``CLAUDE_PID`` only for the landing's own
   host, is the only one), its ``LandingOrder``, and the detached landing
   mode (``watch_landing``). Since increment 6 (:need:`DEC_ADR_031_D15`,
   :need:`DEC_ADR_031_I6`) that mode waits ``CLOSE_DELAY_SECONDS``, reads
   the stamp and the window's attention record once, and ends the same
   ``claude`` through ``end_then_close_tab`` unless a prompt came since the
   landing, writing the one outcome through ``domains/session``.

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_D1`,
   :need:`DEC_ADR_038_D6`, :need:`DEC_ADR_038_I1`) the landing closer no
   longer has a detached mode of its own: ``LandingCloser.schedule`` starts
   the hand-over (``DetachedCloser.hand_over``, ``python -m
   invariant.cli.session_next``), and ``end_landed_window`` is the end the
   hand-over asks once its successor is bound: the prompt count against the
   stamp, the same ``claude`` (pid, start, tty), then ``end_then_close_tab``.

   Since ADR-042 increment 1 (:need:`DEC_ADR_042_D2`, :need:`DEC_ADR_042_I1`)
   that end is forced: ``end_landed_window`` takes ``force_after``
   (``oracle.chain.kill_after``, which the composition root passes) and
   hands it to ``end_then_close_tab``; ``claude_code_seams`` carries
   ``send_sigkill`` as the seams' ``kill``. A window the person typed into
   is still ``users``, never forced (ADR-042 ruling 3).

   Since ADR-042 increment 6 (:need:`DEC_ADR_042_I6`), ``ReapEnder``, the
   reaper's ``WindowEnder`` (``patterns.rst#gof.adapter`` over
   ``end_landed_window``): ``ps`` asked first that the pid is still the
   Claude the scan saw (start and tty), then ``end_landed_window`` over the
   host seams it is handed and the attention records under the window's
   state root (``attention_reader``, which ``window_seams`` shares), forced
   after the bound the reaper passes.

   **Never does:** decide which window may close; the close guards do. End
   a window on a doubt: an unreadable stamp or record, a changed process.
   Wait on the background ledger, the carrier or the turn; launch a
   successor (``cli/session_next`` does).

.. comp:: ``cli/signed_verdicts`` (retired)
   :id: COMP_CLI_SIGNED_VERDICTS

   **Retired** by ADR-040 increment 5 (:need:`DEC_ADR_040_D10`,
   :need:`DEC_ADR_040_I5`): the module, ``invariant guidelines verdicts
   propose`` and its parser entry are gone, with no shim. It owned that
   command (ADR-037 increment 5, :need:`DEC_ADR_037_D17`,
   :need:`DEC_ADR_037_D19`): a review's verdicts filed as one signing
   request and recorded once the owner signed the ones kept. A judgement
   verdict is now recorded only with ``verdicts submit`` and overseen after
   the fact (ADR-040 ruling 1, :need:`DEC_ADR_040_D1`). The component is
   kept so the decisions and work items that name it still resolve; no
   module answers to it, and nothing new may.

.. comp:: ``cli/signed_entries``
   :id: COMP_CLI_SIGNED_ENTRIES

   **Owns:** ``CliEntryModels`` (ADR-037 increment 7,
   :need:`DEC_ADR_037_D23`, :need:`DEC_ADR_037_D28`), the Adapter that
   implements ``domains/queue.EntryModels``: the model line from the user
   config's ``signing`` block over the host's defaults
   (``cli/main.host_model_line``), the forbidden list
   (``cli/main.host_forbidden_models``), the project's identity
   (``core/identity``'s key, else its main checkout's folder), ``sign``
   through ``domains/signing.RulingSigning`` over the signing home with the
   seams ``cli/main`` offers the signed route (``_signing_clock``,
   ``_signing_sleep``, ``_signing_announce``), and ``verify`` through
   ``core/signing.verify_record`` with this machine's signers;
   ``NotSigned``, the refusal of a wait that ended unsigned, carrying the
   request; ``refusal``, the document a queue command prints for it. Since
   increment 8 (:need:`DEC_ADR_037_D31`): ``sign`` raises
   ``core/signing.SigningDeclined`` for a request declined on the page, and
   ``refusal`` prints it as ``refused: "declined"`` with the note

   **Never does:** decide that an entry needs a signature
   (``core/modelline`` and ``domains/queue`` do); write the queue; ask at a
   terminal

.. comp:: ``cli/session_next``
   :id: COMP_CLI_SESSION_NEXT

   **Owns:** a finished session's hand-over to its successor
   (:need:`ADR-038 <DEC_ADR_038>` increment 1, :need:`DEC_ADR_038_D1` to
   :need:`DEC_ADR_038_D6`, :need:`DEC_ADR_038_I1`): ``HandOver``, the
   Command whose ``run`` takes its steps in order (choose, claim, launch,
   wait for the bind, close an unbound window and launch once more, mark a
   second failure, end the finished window or ask it); ``HandOverOrder``,
   the value the teardown and ``session next`` hand it, as argv for the
   detached run (``main``); ``HandOverHands``, the role it depends on; and
   ``CliHandOverHands``, the Adapter the composition root builds over
   ``domains/queue``, ``oracle/chain.successor``, the chain ledger
   (``ChainStep.session_start`` and its siblings), ``oracle start-session``'s
   launch, the host's per-process records, ``cli/host_close``'s end, the
   typer under ``oracle/talk.typist`` and the notifier.

   Since ADR-037 increment 7 (:need:`DEC_ADR_037_D25`,
   :need:`DEC_ADR_037_D26`): the launch passes its candidate's entry to the
   start, so the successor runs on the entry's model; a continuation's own
   signing request is asked through ``domains/queue.add_continuation`` in
   the claim, and a request not signed in the wait withholds the hand-over
   (a refusal at the claim), naming the request. Since increment 8
   (:need:`DEC_ADR_037_D32`): a continuation whose model was declined is
   queued on the default model, and the claim tells the domain's ``told``
   line through the notifier; the hand-over goes ahead.

   Since ADR-042 increment 2 (BUG_192, :need:`DEC_ADR_042_D9`,
   :need:`DEC_ADR_042_I2`): at the end of the bind wait, ``busy_window``
   judges the successor's attention record (``HandOverHands.busy``, through
   ``HandOverParts.activity`` and ``host_of``); a busy window is told to
   bind (``HandOverHands.nudge``, typed through the ``type`` hand), waited
   for once more, and, still unbound, left running with its entry failed
   ``ATTENTION_REASON``; only an idle window is closed and launched again.
   Since increment 3 (BUG_191, :need:`DEC_ADR_042_D10`,
   :need:`DEC_ADR_042_I3`): an entry that failed is followed by the next
   runnable one, chosen again, up to ``failover`` further entries
   (``oracle.chain.failover``); spent, or nothing runnable, the notice and
   the finished window's line say the chain is idle and how to start it.
   Since ADR-038 ruling 14 (BUG_195, :need:`DEC_ADR_038_D11` to
   :need:`DEC_ADR_038_D14`): a ``held`` verdict is withheld as any other,
   its notice and line naming the loop and the wait to drop; the successor's
   first prompt ends with the candidate's ``note`` when it was started out
   of rank.
   Since BUG_196 (:need:`DEC_ADR_038_D15`): ``choose`` reads its inputs
   through ``ChainStep.settled_inputs``, so the real run and ``--dry-run``
   both choose over the queue as this session's own entry, settled, leaves
   it.

   **Never does:** decide what runs next (``oracle/chain.successor`` does);
   write the queue but through ``domains/queue``; end a window before its
   successor is bound, or on a doubt; end a busy successor window that has
   not bound (ADR-042 ruling 5); queue a triage or a retry; pause the
   chain.

Shipped data
~~~~~~~~~~~~

The state machines under ``data/machines`` are the elements of :doc:`state_model`.

.. comp:: ``data/profiles``
   :id: COMP_DATA_PROFILES

   **Owns:** the enforcement profiles, each rule's level by name, which
   ``core/rules`` merges with a manifest's ``enforcement.rules``;
   ``agents.judge_agent_ran`` blocks in ``standard`` and ``strict`` and
   warns in ``loose`` (:need:`DEC_ADR_040_D6`), and so do ``build.passes``
   and ``lint.clean`` (:need:`DEC_ADR_041_I1`, :need:`DEC_ADR_041_I2`).

.. comp:: ``data/agents``
   :id: COMP_DATA_AGENTS

   **Owns:** the host-neutral agent sources (``feature-architect``,
   ``compliance-reviewer``, ``guideline-judge``, ``backlog-curator``,
   ``bug-reproducer``) that ``core/agents`` parses and a host renders.

   ``guideline-judge`` (:need:`DEC_ADR_040_D6`, :need:`DEC_ADR_040_I2`),
   tier ``deep``, capabilities read and shell, judges every judgement rule
   the change owes, records the verdicts with ``invariant guidelines
   verdicts submit``, and changes no file. Its report names each fail with
   its kind of fix (``design`` or ``local``, as ``guidelines show`` prints
   it) and flags ADR-worthy findings and ``owner: user`` rules. Where
   ``agents.roles.judge`` names an agent (``invariant config show``, asked
   at run time, since the role may be set at any level after the install)
   and a ruleset is configured, ``compliance-reviewer`` records no verdict:
   it lands, fixes local fails and hands back ``VERDICT: REJUDGE`` naming
   the rules the fix made stale, or advances to the build state and hands
   back ``VERDICT: DESIGN-FIX`` naming the design fails. The parent loops
   the dispatches (:need:`DEC_ADR_040_D7`; a rule standing ``overturned`` is
   the user's fail and takes the same routes, :need:`DEC_ADR_040_B203`):
   judge, then lander; on
   ``REJUDGE`` the judge again, then the lander; on ``DESIGN-FIX``
   ``feature-architect``, which updates the design documents first and then
   the code with its tests, then the judge, then the lander. ADR-worthy
   findings and findings on ``owner: user`` rules go to the user. No
   subagent dispatches another. Where no judge role is configured,
   ``compliance-reviewer`` judges as before. The judge's and the lander's
   parent instructions open their briefs with the oversight paragraph.

   No shipped agent or template names ``session handoff``
   (:need:`DEC_ADR_031_D11`, :need:`DEC_ADR_031_I3`): the
   compliance-reviewer queues a successor with ``invariant queue add``
   before the teardown, and the teardown's hand-over (``invariant session
   next``) starts it; a session wanting a fresh window for its own
   continuation runs ``invariant session next``; none names ``oracle
   close-host`` for its own window (:need:`DEC_ADR_038_I1`); and a test fails
   on the name in the package data.

   ``feature-architect`` and ``compliance-reviewer`` record every run of a
   change scoped to its affected tests, each passed as a ``--selector``: the
   touched files' tests and the tests of the modules that import a touched
   module, with or without a sweep cadence. The whole suite runs on a
   schedule outside working hours, through ``invariant sweep run`` on the
   cadence. A change owes a full run, once on the final tree, only when a
   touched path is under ``methodology.gates.schedule.held_paths``
   (:need:`ADR-010 <DEC_ADR_010_D8>` D8 and :need:`D10 <DEC_ADR_010_D10>`;
   :doc:`manifest`, "A sweep cadence"). Where ``cadence_days`` is null, the
   agents still run scoped only, and their report recommends a cadence so an
   evening sweep holds the gates. The text reads the manifest's keys, never
   one project's values.

   The same two name the default guidelines in their steps
   (:need:`ADR-032 <DEC_ADR_032_D10>` D10, :need:`I4 <DEC_ADR_032_I4>`):
   ``feature-architect``'s design gives each affected component its layer
   and shows each new or changed arrow pointing inward, writes a SOLID block
   naming the five principles one by one, names each new abstraction's
   catalogue pattern or why none fits, and edits the design documents before
   leaving the design state (``docs.ahead_of_code``); its Boy-Scout pass
   applies the five principles to every touched file.
   ``compliance-reviewer``'s review carries a cited verdict on each
   ``solid.*`` rule by name, the derived layer rules' findings, the pattern
   rule, ``docs.design-before-code`` and ``docs.ahead_of_code``'s result.
   Neither waives, answers N/A or downgrades a finding on an ``owner: user``
   rule: each proposes the exception with the exact ``invariant guidelines
   except`` line for the user to run. Both read the ruleset's names and
   degrade to "unmapped", "no catalogue configured" or the checklist where a
   project has none.

   They name the plug-in steps too (:need:`ADR-033 <DEC_ADR_033_D25>` D25,
   :need:`I6 <DEC_ADR_033_I6>`): ``feature-architect``'s design says which
   plug-in each change belongs to, as the derived plug-in rules
   ``guidelines show`` prints say it, or the map entry a new feature adds,
   the registries, composition root and SDK surface it touches, and the
   removal runs it will owe; it records each run ``invariant check
   plugins.removal_proven`` names before its coverage run.
   ``compliance-reviewer``'s review carries a cited verdict on
   ``plugins.features-are-plugins``, the derived plug-in rules' findings and
   ``plugins.removal_proven``'s result. A rule derived from the plugins map
   is refused by ``guidelines except``, so for it both propose the user's
   ruling instead: ``guidelines plugins essential`` or ``approve``, a ruled
   edit to the block, or a baseline of findings older than the change. An
   empty or absent map is said so, never filled with an invented plug-in.

   A blocking ruling is signed, not handed back (:need:`ADR-037
   <DEC_ADR_037_I4>` rulings 8 and 9, I4). Where ``invariant guidelines
   signer list`` names one signer, ``feature-architect`` and
   ``compliance-reviewer`` run a ruling the change cannot land without
   (a finding of an ``Owner: user`` rule that blocks and that they cannot
   fix) themselves, under ``--json``, with ``--to`` the signer's name and
   never ``--by``, which the signing route refuses (:need:`DEC_ADR_040_D4`);
   they
   record ``invariant session report --outcome needs-user`` naming the
   wait (the one report a subagent makes, amending :need:`DEC_ADR_027_D22`),
   keep running the same command until the command's own wait
   (``signing.wait_minutes``) returns a verified signature, then report
   ``working`` and carry the ruleset and ``signed-rulings.jsonl`` as files
   of the change. A refusal is handed back ``[NEEDS-USER]``, never rerun.
   Optional proposals stay lines in the report, and with no signer, or
   several, every ruling is proposed as before. Neither answers a ruling's
   question, nor edits the ruleset, the signers or the log by hand.

   A judgement verdict is the reviewer's own record, not the user's
   signature (:need:`ADR-037 <DEC_ADR_037_D21>` ruling 15, IDEA_085,
   amending :need:`DEC_ADR_037_D20`). The agent that judges
   (``guideline-judge`` where a judge role is configured, else
   ``compliance-reviewer``) writes every
   owed verdict into one file outside the tree and runs ``invariant
   guidelines verdicts submit`` itself; a refusal names the predicate it
   fixes, and an accepted submission lets the review proceed with no
   signing request. Where its host denies that command, it bails
   ``[NEEDS-USER]`` naming the submit line for the user; no template runs
   ``guidelines verdicts propose`` and the report has no ``SIGNED VERDICTS``
   block (:need:`DEC_ADR_040_D5`). Its parent instruction, and the
   judge's, opens the invocation prompt with the oversight paragraph of the instruction
   file's ``guidelines/index`` block (:need:`DEC_ADR_040_D2`), so the
   user's ruling is in the brief the subagent reads.

   The design agent follows a signed entry's model (:need:`ADR-037
   <DEC_ADR_037_D27>` ruling 24, IDEA_087): ``feature-architect``'s parent
   instruction dispatches it with the model of the queue entry the session
   was started for, when that entry carries a signed model (``invariant
   queue list`` shows ``model <m>, signed by <name>``), over the
   ``host.tier_map`` its rendered copy names. It names keys and commands,
   never a model.

   **Never does:** compute or write the gate receipt
   (:need:`ADR-026 <DEC_ADR_026>` D3). ``feature-architect`` makes its recorded
   coverage run its last act on the tree and ``compliance-reviewer``'s fast
   path asks ``invariant pipeline receipt``; neither agent hashes a tree or
   writes a file for it.

.. comp:: ``data/scaffold``
   :id: COMP_DATA_SCAFFOLD

   **Owns:** the docs starter's templates (ADR-018 D11) and the one copy of the
   default guidelines (ADR-032 D1, increment 1a): the starter ruleset
   (``guidelines/ruleset.yaml``, version 3: the four layers with empty
   ``paths``, the five ``solid.*`` rules at ``blocker``, ``owner: user``,
   ``patterns.named-or-declined``, ``docs.design-before-code``, the
   mandate's two judgement rules, and ADR-033's judgement rule
   ``plugins.features-are-plugins`` with the empty ``plugins`` block, its
   capability vocabulary D23's eight names and its kit's ``tests`` part
   filled per ecosystem, each with its ``origin``, :need:`DEC_ADR_033_I1`) and the pattern
   catalogue (``guidelines/patterns.yaml``, version 1, 32 entries written for
   it). The index template's toctree names the generated plan page
   (``plan``, ADR-032 increment 6). The ecosystem sets
   (``guidelines/sets/<set>.yaml``, :need:`DEC_ADR_041_I6`): each names the
   ecosystems it serves and holds its sections and rules, which the default
   set takes in for a project declaring one; ``dart.yaml``, for ``dart``
   and ``flutter``, holds ADR-041 D7's three marker rules at ``blocker``,
   ``owner: user``, each ``origin: {set: dart, version: 3}``.

.. comp:: ``data/conformance``
   :id: COMP_DATA_CONFORMANCE

   **Owns:** the conformance scenarios (ADR-012 D11), each a tree, a manifest
   and its steps.

.. comp:: ``data/questionnaire``
   :id: COMP_DATA_QUESTIONNAIRE

   **Owns:** the questionnaire's catalogue (ADR-017 D1), every question
   ``init`` and ``configure`` ask.


Compliance checklist
--------------------

This project's canonical checklist is the engine's guidelines ruleset,
``docs/guidelines/ruleset.yaml``, which the manifest names as
``guidelines.ruleset``. ``invariant guidelines render`` writes it out twice, as
the checklist (:doc:`/checklist`) and as one ``rule`` need per rule
(:doc:`/rules`, ADR-018 D12), and writes the pattern catalogue beside the
ruleset (``docs/guidelines/patterns.yaml``) as :doc:`/patterns` (ADR-032 D5).
The pages are generated, so a rule changes in the ruleset and is never
copied here.

Reviewers take the rules from the engine rather than from this page.
``invariant guidelines show --phase review --touched`` prints the rules a
change's files bring into play, ``invariant check guidelines.mechanical_clean``
evaluates the pattern, boundary and cochange rules over the change, and
``invariant guidelines verdicts show`` lists the judgement rules still owed a
verdict, each submitted with ``invariant guidelines verdict``.

Only a project with no ruleset reviews against a checklist written in its
architecture docs: there, ``compliance-reviewer`` and ``feature-architect`` mark
that checklist's rules by hand. This section deliberately holds no rules of
its own, so with the ruleset configured nothing here is reviewed beside it.

The two flows that matter
-------------------------

Enforcing a transition
~~~~~~~~~~~~~~~~~~~~~~

.. mermaid::

   sequenceDiagram
       participant H as Claude Code
       participant S as shim (bash)
       participant C as CLI
       participant R as rules
       participant ST as store

       H->>S: PreToolUse (Edit) + payload on stdin
       S->>C: invariant hook pre-tool-use
       opt the call's path lies in another project's live session worktree
           C->>C: re-root manifest + store to that project (ADR-011)
       end
       C->>ST: read session + pipeline state
       C->>R: evaluate rules bound to this event
       R-->>C: verdicts, each with a level
       C-->>H: hook JSON — deny (block) / context (warn) / silent (off)

The re-root step is what lets a host rooted in one project govern and record
work done in another project's session (ADR-011). It happens in the CLI, as
``Context.for_payload``, and it changes no arrow. The project is found from the
path itself, through ``MANIFEST`` and ``SESSION``, which the CLI already reads. The
oracle's index is deliberately not consulted, so no
``CLI --> OINDEX`` read joins the hook's critical path.

A rule at ``block`` returns a denial the host enforces. The same rule at ``warn``
returns the same reasoning as injected context and lets the call through. This
is why D10 and D11 compose: level is a property of the verdict's *delivery*,
not of the rule's logic, so a project retunes policy without touching code.

Injecting state instead of rules
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. mermaid::

   sequenceDiagram
       participant H as Claude Code
       participant C as CLI
       participant P as pipeline
       participant F as fsm
       participant R as rules
       participant G as guidelines

       H->>C: UserPromptSubmit
       C->>P: current pipeline state
       P->>F: legal transitions + pending gates from here
       F-->>C: {state, next[], blocked_by[]}
       opt guidelines.ruleset configured (ADR-012 D7, A5 increment 2)
           C->>R: turn_guidelines(manifest, context)
           R->>F: the state's roles, from the pinned machine
           R->>G: select(ruleset, roles, touched paths)
           R-->>C: TurnIndex (plain data)
           C->>G: render_turn_index(index, max_lines)
       end
       C-->>H: additionalContext — where you are, what is legal, what is owed, which guidelines apply

The injected text is a projection of state. It is short because it describes
one node of a graph rather than the whole rulebook, and it cannot go stale
relative to what actually happened, because it is read from the record of what
actually happened.

The guidelines turn index is the same kind of projection (ADR-012 ruling 8,
D7, A5 increment 2). ``build_context`` appends it, so ``UserPromptSubmit``, the
``SessionStart`` greeting and ``invariant context`` carry the same lines.
``core/rules.turn_guidelines`` decides it: with no ``guidelines.ruleset`` it asks
for nothing and reads nothing; otherwise it reads the state's roles from the
machine the pipeline was started under, the session's declared plus changed
files (``touched_paths``, the store's since the session started included in a
store project), the ruleset from the tree in hand and the pin, and
asks ``core/guidelines.select``. The pure renderer ``render_turn_index`` beside it
writes ids and titles under one header, always rules first and listed
whatever the phase and the files (the A5 ruling D12), capped at
``guidelines.injection.max_lines`` with one line naming the
``invariant guidelines show`` command that prints the rest. It carries no
statement and no verdict standing (D10). No pipeline lists the always rules
alone; a landing or abandon state lists nothing. A ruleset that does not load,
a tree digest that differs from the pin (DN-6), and an exception inside the
projection are one line each; an exception in the host's own step is silence.

With that, all three of ruling 8's layers are built (ADR-012 D7; A5 closed
with increment 4):

+-------+--------------+-----------------------+--------------------------------+----------------------------------------+
| Layer | Carries      | Where                 | Decided by                     | Written by                             |
+=======+==============+=======================+================================+========================================+
| Block | the rule     | the                   | ``core/rules.plan_render``     | ``core/guidelines.render_index_block`` |
|       | index, the   | ``guidelines/index``  |                                |                                        |
|       | ``always``   | block in each         |                                |                                        |
|       | rules with   | instruction file,     |                                |                                        |
|       | their        | rendered by           |                                |                                        |
|       | statements   | ``guidelines render`` |                                |                                        |
|       |              | (A2 increment 4)      |                                |                                        |
+-------+--------------+-----------------------+--------------------------------+----------------------------------------+
| Turn  | the always   | ``UserPromptSubmit``, | ``core/rules.turn_guidelines`` | ``core/guidelines.render_turn_index``  |
|       | rules, then  | the ``SessionStart``  |                                |                                        |
|       | the current  | greeting and          |                                |                                        |
|       | state's      | ``invariant context`` |                                |                                        |
|       | rules over   | (A5 increment 2)      |                                |                                        |
|       | the          |                       |                                |                                        |
|       | session's    |                       |                                |                                        |
|       | files, ids   |                       |                                |                                        |
|       | and titles   |                       |                                |                                        |
+-------+--------------+-----------------------+--------------------------------+----------------------------------------+
| Edit  | the edit's   | ``PostToolUse``,      | ``core/rules.edit_advisory``,  | ``core/guidelines.render_edit``        |
|       | new pattern  | after an edit lands   | ``edit_guidelines``            |                                        |
|       | and boundary | (A3 increment 8, A5   |                                |                                        |
|       | findings,    | increment 3)          |                                |                                        |
|       | then the     |                       |                                |                                        |
|       | statements   |                       |                                |                                        |
|       | of the       |                       |                                |                                        |
|       | judgement    |                       |                                |                                        |
|       | rules the    |                       |                                |                                        |
|       | edited file  |                       |                                |                                        |
|       | brings into  |                       |                                |                                        |
|       | play         |                       |                                |                                        |
+-------+--------------+-----------------------+--------------------------------+----------------------------------------+

All three share the one cap, ``guidelines.injection.max_lines``. When the
ruleset has always rules and no instruction file carries the block, ``doctor``
and ``guidelines.generated_current`` say so (A5 increment 4), since only the
turn layer then carries them.

Where things live at rest
-------------------------

::

   <project>/
     .claude/
       invariant.yaml          the manifest — the only project-aware artifact
       invariant/
         state/                gitignored; per-session JSON + locked registry
           stats/              one raw telemetry record per host session;
                               REBUILDABLE from the host's transcripts, except
                               where `stats archive` has promoted it
       hooks/                  thin shims that exec the CLI
       agents/                 \
       commands/                > managed host assets: library copies carry an
       skills/<name>/SKILL.md  /  in-frontmatter marker (source, overlay and body
                                  digests); project-owned files are checked for
                                  LOADABILITY but never for drift
     docs/                     the docs project (ADR-018 D3): conf.py,
                               index.rst and the pinned requirements.txt; its
                               .venv (`docs venv`) is gitignored, and the
                               strict build writes under the state root
       architecture/           paths.docs: the architecture pages the
                               docs-first gate reads, element needs on them.
                               `init` writes the starter's overview.rst ONLY
                               when the directory is absent; the file is the
                               project's from then on
       decisions/              one record page per ADR, decision needs
                               (`docs decision new`, `docs migrate adr`)
       backlog.rst             items.path under sphinx_needs: every work item
                               an idea or bug need
       rules.rst, checklist.rst  generated by `guidelines render` (D12)
       patterns.rst            generated by `guidelines render` from the
                               ruleset's catalogue (ADR-032 D5)
       guidelines/ruleset.yaml guidelines.ruleset, named explicitly: the
                               project's coding guidelines (ADR-012 D3), in
                               the docs project (ADR-020 D10)
       guidelines/patterns.yaml the pattern catalogue the ruleset's
                               `catalogue` names, copied by `init` (ADR-032 D5)
       guidelines/signed-rulings.jsonl  the signed rulings, one record a
                               line, appended beside the ruleset (ADR-037 D4)
       agents/<name>.yaml      by convention, an agent overlay agents.overlays
                               names (ADR-012 D8); never read unless named, and
                               never exempt from isolation
       reports/                paths.reports — the rendered, committed telemetry
                               report. Scrubbed: session names and bare dates,
                               never a host identifier (ADR-002 D7)
       sweeps/                 paths.sweeps — one committed JSON record per
                               sweep, `<date>-<12 hex>.json`: hashes, a bare
                               date, relative paths, a command key (ADR-010 D9)

One directory lives outside every project, and it is per USER rather than
per repository:

::

   ~/.invariant/               $INVARIANT_HOME overrides it (ADR-007)
     config.yaml               the user level of the config, when written:
                               defaults, repos, store_naming (ADR-014 D3);
                               signing: the signers' public keys and the wait
                               (ADR-037 D2)
     stores/<name>/            a store, a git repository, when created by
                               `store init` without a path (ADR-014 D2); its
                               docs lease, untracked, in
                               .git/invariant/locks/docs.json (ADR-014 D5,
                               increment 4a; state model, "Storage layout")
     projects.json             the oracle's project index; one entry per state root
     locks/projects.lock       advisory lock for the index's read-modify-write
     locks/alerts.lock         advisory lock for the alert ledger
     oracle/snapshot.json      the watcher's last tick; derived, safe to delete
     oracle/alerts.json        the rising-edge de-dup ledger; derived, safe to delete
     oracle/watcher.log        the launchd agent's stdout and stderr
     web/devices.json          paired devices' token hashes and pending pairing
                               codes for `oracle web`; a source of truth, 0600
     web/actions.log           one line per start and end of an action from the
                               page; a record, never rewritten, 0600
     web/phone-rules.json      every "always allow" given from a phone (ADR-029
                               inc 6); a record, 0600
     web/tls/oracle.pem        the page's HTTPS certificate chain and its key,
                               from Tailscale; 0600 in a 0700 directory, safe to
                               delete (asked for again)
     locks/devices.lock        advisory lock for its read-modify-write
     signing/                  signed rulings' requests, their signatures,
                               pending registrations, creation challenges and
                               the spent nonces (ADR-037 D8); 0600 in a 0700
                               directory, under signing/locks/
     locks/phone-rules.lock    advisory lock for web/phone-rules.json's

   ~/Library/LaunchAgents/dev.invariant.oracle.plist
                               the agent `oracle install` writes; `uninstall` removes it

**Accepted, not built: a project-level .invariant folder**
(:need:`DEC_ADR_034`, accepted 2026-11-27, not yet built; IDEA_079). The ``<project>/``
tree above changes where invariant's own files sit: ``.invariant/`` holds
the manifest, a store project's pointer (``store.yaml``, today's root
``.invariant.yaml``), the memory store's default, the session worktrees' default
directory and the outside-git state fallback, and ``.claude/`` keeps only
what the host reads (hooks, agents, commands, skills, settings). A new
entities module, ``core/layout``, will own the folder's name and its parts,
with ``core/manifest``, ``core/storemigrate``, ``core/rulings``,
``core/rules``, ``domains/session`` and ``hosts/claude_code`` reading it
(each arrow inward), and a new ``layout`` command group will migrate a
project. The legacy ``.claude/`` paths stay readable until every managed
project has migrated. The tree above describes the layout as built.

The per-user directory holds no project's runtime state — only which
projects exist, and what the watcher derived from them. The one
thing of the oracle's inside a project is the attention sidecar,
``<state root>/attention/``, which that project's own hooks write.

**Built (ADR-014 increment 2): records in a store.** A project may place
each record type (docs, backlog, memory, reports, sweeps; guidelines from
increment 4) in a store, a separate git repository at any path,
``~/.invariant/stores/<name>/`` by default, with its own ``invariant.yaml``
(D1, D2). Such a project's repository carries nothing of invariant's, or only
a minimal pointer, ``.invariant.yaml``; its git directory carries the identity
ID and the runtime state, neither tracked. The home holds ``config.yaml``, the
user level of the configuration, when written: its ``defaults`` apply below
every project's own settings, in-repo projects included, and are named by
``config show`` and ``doctor``; its ``repos`` map takes a repo's identity to its
store. ``invariant store init`` and ``store link`` write it. The state root does not move: runtime state
stays in the repo's git common directory. Since ADR-020's switch the store
is ``init``'s default home (below), and an in-repo project resolves as
before. ``core/home`` resolves the home for the manifest and the oracle
alike.

**Built (:need:`ADR-014 <DEC_ADR_014>` D11, amended by
:need:`DEC_ADR_020_D9`; increment 3, :need:`DEC_ADR_014_I3`).** Nothing of a
host is ever installed in the home. Hooks and agents are installed only when
the user says so, per project (``init``'s ``host:install``, default no, or
``hooks install`` and ``agents install``): committed under ``.claude/``
(``records.hooks``/``agents: repo``, the tree above), or, ``local``, in the
same ``.claude/`` with the hook entries in ``settings.local.json``, every
path listed in the clone's ``.git/info/exclude`` and a receipt at
``<state root>/host/claude_code/installed.json``, so nothing is committed,
the shared ``.gitignore`` is untouched and uninstall is exact. ``session
isolate`` renders that wiring into each new worktree.

**Built (:need:`ADR-020 <DEC_ADR_020>` increment 3, the switch;
:need:`DEC_ADR_020_I3`).** The store is ``init``'s default home for a
project's configuration and records (:need:`DEC_ADR_020_D1`), in every mode:
a fresh ``init`` in a git repository makes a store project at
``~/.invariant/stores/<name>/`` (or the store ``--store`` names), with every
record in the store and the docs project at ``invariant-docs/`` there, and
writes nothing to the repository's working tree: no ``.claude/``, no
``.gitignore`` line. Its hooks and agents exist only if the user chose to
install them, locally (:need:`DEC_ADR_020_D9`). The ``<project>/`` tree
above is the in-repo layout a project opts into with ``init --home repo``
to share its configuration through the repository (teammates, CI,
pull-request review), and the one outside a git repository. The two homes
are exclusive, and ``store migrate`` moves everything between them
(:need:`DEC_ADR_020_D3`). Existing projects, invariant and Heap among them,
are unchanged (:need:`DEC_ADR_020_D2`).

**Built (:need:`ADR-020 <DEC_ADR_020>` increment 1, :need:`DEC_ADR_020_D8`,
:need:`DEC_ADR_020_I1`).** A new project's docs project is ``invariant-docs/``,
a folder only invariant owns, at the repository root, or at the store root
under the same relative name; ``init`` writes ``docs.needs.srcdir:
invariant-docs`` and ``paths.docs: invariant-docs/architecture`` explicitly, so
the load-time defaults do not move. invariant itself keeps ``docs/``.

**Built (:need:`DEC_ADR_020_D10`).** A new project's guidelines ruleset follows
its docs project: ``init`` writes it at
``invariant-docs/guidelines/ruleset.yaml`` and names it in
``guidelines.ruleset``, so a fresh ``init`` writes no ``docs/`` folder at all,
and a documentation repository's own ``docs/`` is never written into.
invariant keeps ``docs/guidelines/ruleset.yaml``.

invariant's own repository also carries ``design/archviz/``: the Archviz
design system (tokens, diagram components and the scripts that build them)
for the sphinx-needs architecture docs, groundwork for a docs theme. It is
not part of the engine: nothing under ``src/`` reads it, and no project
receives it.

Configuration and knowledge are committed. Runtime state never is — it is
machine-local, session-scoped, and would conflict constantly between
concurrent sessions.

The report store is the one place those two meet, which is why it is declared
in the manifest rather than assumed: the raw records stay in the private state
root and the *rendering* of them is committed, so what leaves the machine is
decided by a renderer that can be read rather than by a directory somebody
remembered to gitignore.

The sweep store (``paths.sweeps``) is the second, and the first the engine
commits itself: a sweep's record is derived from a run, carries nothing but
hashes, a bare date, relative paths and a command key, is scanned by the
project's own privacy scanner, and is committed with the items it filed so
that every clone reads the same baseline (ADR-010 D9).
