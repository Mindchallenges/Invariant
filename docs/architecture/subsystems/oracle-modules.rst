The oracle's modules, drawn
===========================

What the oracle's modules call, each arrow with what it carries:

.. mermaid::

   graph TD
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
           OBATCH["batch: which entry of a batch starts next, and why not the others (ADR-046 D5, D22)"]
           OBATCHSTEP["batchstep: a batch on the ledger: a tick, the fill, a hand-over in it, its end (ADR-046 D4, D7)"]
           OBATCHVIEW["batchview: a batch as who asks sees it (ADR-046 D21)"]
           OBATCHSWITCH["batchswitch: a batch planned, switched on and off, added to, its limit (ADR-046 D10)"]
           OSTART["startsession: start-session's facts and refusals (ADR-009 D16); open_windows, job_window (ADR-038 D18)"]
           OSTARTPOLICY["startpolicy: what follows from who made a chained start, one table entry a starter (ADR-038 D21)"]
           OUSAGE["usage: the plan_usage fact, its file, the hold (ADR-027 ruling 10)"]
           OCHAINVIEW["chainview: the chain as the phone reads it, its offers and steps (ADR-027 inc 3)"]
           OPUSH["push: web push, its key, subscriptions and notifier (ADR-027 inc 4)"]
           OALERTS["alerts: how each device stands with alerts (BUG_237)"]
           OTALK["talk: the SessionTalk seam, last_message, turns (ADR-029 inc 1, 2); Talker: send, stop, answer (inc 3 to 6)"]
           OPHONE["phonerules: web/phone-rules.json, every allow-always given from a phone (ADR-029 inc 6)"]
           OTDRIFT["talkdrift: NotingTalk, the seam's decorator; TalkDrift, what the page could not read (ADR-029 inc 7)"]
           OSIGN["signing: SigningPage, the Signatures section's reads and posts, a further key's approval (ADR-037 D9, D12)"]
           OREVIEWS["reviews: Reviews, the read-only port; ReviewReader, the landings and their verdicts (ADR-040 inc 3); why a landing is named (ADR-043 inc 3)"]
           OREVACT["reviewactions: Overturn… on a feed verdict, its key, offers and step (ADR-040 inc 4)"]
           OATTACH["attach: Open in Terminal, its key, offer and step, and oracle attach's lookup (ADR-042 D4, inc 5)"]
           OREAPER["reaper: ends invariant's own launched Claude once its session ended; the ReapWindows and WindowEnder ports (ADR-042 D5, inc 6)"]
           OAPPAPI["appapi, appfiles, exchange, keepalive, routes, contract: the app's side of the web agent (ADR-045 I4)"]
           OREADS["reads, sessionreads, titles, waits: the machine as values (ADR-045 I5)"]
           OAHEAD["ahead, lastlook, glances: the machine read before it is asked for (ADR-050)"]
           OPROJ["projectreads, keptrules: what a read asks of a project (ADR-050 D7, D9)"]
           OHIST["history: when each start ended (ADR-045 I5)"]
           ODEEDS["deeds, deedwords, actionroutes: what a task's sheet may do (ADR-045 I7)"]
           OSHEETS["sheets: what a command is on a sheet, for both pages (ADR-045 I27B)"]
           OFRONT["frontdoor: what stands before and beside the app, and what moved (ADR-045 I27B, I27C)"]
           OQSTEP["questionstep, typed: what a tick owes the questions (ADR-045 I8)"]
           OTREADS["talkreads: one read of a conversation, for both pages (ADR-045 I15)"]
       end
       CROOM["core: room"]
       CSHARE["core: sharing"]
       CDOCLOCK["core: doclock"]
       CGUIDE["core: guidelines"]
       CHOME["core: home"]
       CQUEUE["core: queue"]
       CSUGGEST["core: suggestions"]
       CSIGNING["core: signing"]
       CSIGNSTORE["core: signingstore"]
       CSTEPS["core: steps"]
       CSUITES["core: suites"]
       QUESTD["domains: questions"]
       FSM["core: fsm"]
       GIT["core: git"]
       MANIFEST["core: manifest"]
       PIPELINE["domains: pipeline"]
       RULES["core: rules"]
       SESSION["domains: session"]
       SIGNDOM["domains: signing"]
       STORE["core: store"]
       WORKITEM["domains: workitem"]
       OWATCH --> OSCAN
       OWATCH --> OSIG
       OWATCH --> OINDEX
       OWATCH --> ONOTIFY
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
       OTUI --> ODASH
       OTUI --> OACT
       ODASH --> OWATCH
       ODASH --> OSIG
       ODASH --> OSCAN
       OACT --> OSIG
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
       OLAUNCHD -. its second plist runs oracle web --wait .-> OWSVC
       OWSVC --> OWEB
       OWSVC --> ODEV
       OWSVC --> OWACT
       OWSVC --> OSCAN
       OWSVC --> OINDEX
       OWSVC --> OTLS
       OTLS --> OWEB
       OTLS --> OHOME
       OCLOSE --> OSCAN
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
       OCHAINSTEP -- "decide, follow's answers, stuck, the health, waiting and crash lines (ADR-038 inc 2)" --> OCHAIN
       OCHAINSTEP -- "HomeStore: oracle/chain.json under locks/chain.lock" --> OINDEX
       OCHAINSTEP -- "carried_reason; mark, requeue, after_reproduce on a queue in memory (ADR-038 D15)" --> CQUEUE
       OCHAINSTEP -- "beside: a project with a batch, its reservation and launch handed in (ADR-046 D7)" --> OBATCHSTEP
       OBATCHSTEP -- "choose, members" --> OBATCH
       OBATCHSTEP -- "withheld; the verdict a hand-over reads" --> OCHAIN
       OBATCHSTEP -- "Sharing, as the hand gives it: who runs, who waits (ADR-046 D13)" --> CSHARE
       OBATCHSTEP -- "room_for: whether the machine has room (ADR-046 D19)" --> CROOM
       OBATCHVIEW -- "halted, late: what a running task does" --> CSHARE
       OBATCHVIEW -- "lost_line" --> OCHAIN
       OBATCHSWITCH -- "choose, members: the plan" --> OBATCH
       OBATCHSWITCH -- "the batch on the ledger, its end" --> OBATCHSTEP
       OBATCHVIEW -- "the kinds of a reason" --> OBATCH
       OBATCHVIEW -- "why nothing starts: the kinds of a hold" --> OBATCHSTEP
       OBATCH -- "waiting, loops, held_by: read only" --> CQUEUE
       OBATCH -- "taken: whether a part is free" --> CSHARE
       OBATCH -- "Candidate, reproducing, the settings" --> OCHAIN
       OCHAINSTEP -- "chain notices" --> ONOTIFY
       OPUSH -- "a notifier behind the seam" --> ONOTIFY
       OPUSH -- "a send skips an unpaired device" --> ODEV
       OWEB -- "subscribe, unsubscribe, the key for the view" --> OPUSH
       OPUSH -- "standings, and why one ended" --> OALERTS
       OPANEL -- "the standings' names" --> OALERTS
       OCHAIN -- "rank_key, BACKLOG, the reproduction's outcome words (inc 5)" --> CQUEUE
       OPANEL -- "BLIND_RUNS: the reproduction's words (inc 5)" --> CQUEUE
       OUSAGE -- "HomeStore: oracle/usage.json" --> OINDEX
       OCHAINSTEP -- "hold, spent: the weekly-usage hold" --> OUSAGE
       OCHAINSTEP -- "turn_state's idle: an ongoing landed window's work over" --> OSIG
       OCHAINSTEP -- "open_windows; job_window: whether a job still has its window (ADR-038 D18)" --> OSTART
       OCHAINSTEP -- "policy_of: whether a start waits for its launcher, its tries, its bind bound (ADR-038 D21)" --> OSTARTPOLICY
       OWATCH -- "lost_jobs, handed to assess (ADR-038 D22)" --> OCHAINSTEP
       OWACT -- "read, derive: the chain's offers and the argv an action runs" --> OCHAINVIEW
       OWEB -- "view: the panel's groups, cards and screens" --> OPANEL
       OWACT -- "confirm and result words" --> OPANEL
       OPANEL -- "the action names: the chain's cards, line and screen words" --> OCHAINVIEW
       OWEB -- "excerpts: each live window's last message, read for the view (ADR-029 inc 1); /api/session: read_turns, cursor, offered (inc 2)" --> OTALK
       OTALK -- "an always's rule, recorded (ADR-029 inc 6)" --> OPHONE
       OWEB -- "/api/rules, /api/rules/remove (ADR-029 inc 6)" --> OPHONE
       OTDRIFT -- "implements SessionTalk; an Unreadable's reason and version (ADR-029 inc 7)" --> OTALK
       OCHAINVIEW -- "read_ledger: oracle/chain.json, without its lock" --> OCHAINSTEP
       OCHAINVIEW -- "the kinds of a reason: whether a session by hand holds a batch (ADR-046 I8)" --> OBATCH
       OCHAINVIEW -- "that a batch gave up starting" --> OBATCHSTEP
       OCHAINVIEW -- "read_queue, queue_path: read only" --> CQUEUE
       OCHAINVIEW -- "standing, awaiting, behind: of each suggestion (BUG_287)" --> CSUGGEST
       ODEEDS -- "times: the day each way of putting off means (BUG_287)" --> CSUGGEST
       ODEEDS -- "AUTO, OFF: the setting for the items a dismissal lets loose (BUG_287)" --> OCHAIN
       OCHAINSTEP -- "until: one put off is not said (BUG_287)" --> CSUGGEST
       OREADS -- "PutOff, times, handed on" --> CSUGGEST
       OCHAINVIEW -- "hold, spent: the weekly-usage hold" --> OUSAGE
       OCHAINVIEW -- "STUCK, STUCK_REPORTED: the stuck sessions in the read (ADR-038 inc 2)" --> OSIG
       OCHAIN -- "STUCK_REPORTS: a stuck session's reason in one at a time (ADR-038 inc 2)" --> OSIG
       OCHAINVIEW -- "a backlog proposal's title, read only" --> WORKITEM
       OSIGN -- "SignerApproval: a further key approved by a signature of its name's key (ADR-037 D12)" --> SIGNDOM
       OWEB -- "/api/signing/register, /api/signing/sign, /api/signing/approve, /api/signing/decline; the Signatures view (ADR-037 D9, D15, D30)" --> OSIGN
       OSIGN -- "read_registration, verify_assertion, challenge" --> CSIGNING
       OSIGN -- "requests, registrations, challenges, signatures; the spent nonces (ADR-037 D12)" --> CSIGNSTORE
       OSIGN -- "load_user_config: the signers and the revoked keys" --> CHOME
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
       OHOME -- "invariant_home: the one resolution of the home" --> CHOME
       OSCAN -- "docs_lock_views: the lease record read for each session row (inc 4b)" --> CDOCLOCK
       OSCAN -- "open_debts, debt_summary" --> CSTEPS
       OSCAN -- "last_tests, whose: a red run of any ecosystem (ADR-045 I3)" --> CSUITES
       OWEB -- "AppFront, once the Host and the token are checked (ADR-045 I4)" --> OAPPAPI
       OAPPAPI -- "Device" --> ODEV
       OWEB -- "find, read, bind, confirm (ADR-045 I15)" --> OTREADS
       OTREADS -- "read_turns, fingerprint, offered" --> OTALK
       OCHAINVIEW -- "DEEDS offered and derived beside its own (ADR-045 I7)" --> ODEEDS
       OWACT -- "which step a command is, why it failed" --> OSHEETS
       OPANEL -- "a command's line, its place, what goes" --> OSHEETS
       ODEEDS -- "the same, for a sheet of the app" --> OSHEETS
       OWEB -- "the page before trust, the manifest, the icons, the worker" --> OFRONT
       OPAGE -- "the manifest, the touch icon, its own address" --> OFRONT
       OPANEL -- "the words of its commands" --> ODEEDS
       ODEEDS -- "window_of: may this window be closed?" --> OCLOSE
       ODEEDS -- "confirm, act, job: actionroutes" --> OWACT
       OCLOSE -- "WAITING, TURN_IDLE" --> OSIG
       OAHEAD -- "one document, one moment" --> OREADS
       OAHEAD -- "snapshot.json, where it will do" --> OWATCH
       OREADS -- "a project's backlog" --> OPROJ
       OCHAINVIEW -- "settings, backlog, the queue's place" --> OPROJ
       OREVIEWS -- "settings, the queue's place, the ruleset" --> OPROJ
       OPROJ --> CGUIDE
       OPROJ --> MANIFEST
       OREADS --> OSCAN
       OREADS --> OHIST
       OREADS --> OSIG
       OREADS --> CQUEUE
       OREADS -- "the items' titles" --> WORKITEM
       OWATCH -- "the questions' step, last (ADR-045 I8)" --> OQSTEP
       OQSTEP -- "due, settle" --> QUESTD
       OQSTEP -- "the notice" --> ONOTIFY
       OQSTEP -- "which windows are open and idle" --> OSCAN
       OQSTEP -- "HomeStore: typed.json" --> OINDEX
       OHIST -- "append_private" --> OHOME

The app's own features, the lines, a question, the library, the settings and a conversation, are
drawn with the app: :doc:`oracle-app`. ``OCHAINSTEP`` tells each start's end to a callable the
command line fills with ``OHIST``'s ``note``, so no arrow leaves it for the history.
