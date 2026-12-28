The oracle
==========

.. sub:: The oracle
   :id: SUB_ORACLE
   :part_of: SYS_INVARIANT
   :uses: SUB_ENGINE, SUB_USE_CASES

   ``src/invariant/oracle/``: the view over every project on the machine, the
   chain that starts the next task, and the page on the phone. It never imports a
   host: the command line hands it what it needs.

Its page on the phone, a Next.js app at ``/`` with the old page behind it at ``/old``, is a subsystem of its own:
:doc:`oracle-app`. The halves of its features are modules of ``oracle/`` and drawn there.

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

``oracle/``
-----------

The Session Oracle: a machine-wide view of every session in every invariant
project (IDEA_012). Its seven increments have all shipped, and the web page
over Tailscale (IDEA_023) is shipping in increments; see
:doc:`oracle.md </architecture/oracle>`.

The Session Oracle
------------------

A machine-wide view of every running session in every invariant project. It
says which one needs you and recommends the exact next command for each one
(IDEA_012). The decisions behind it are recorded in ADR-007.

The oracle was built in seven increments, each landing on its own. All seven
have shipped, so v1 is complete and this page describes the current
behaviour. The follow-ons (phone push, a status line, web and artifact
dashboards, more actions, an idle alert) are their own ideas, IDEA_013 to
IDEA_018, and IDEA_023, the web dashboard over Tailscale, whose three
increments have shipped: the page, confirm-first actions from it, and the
page served always by a second LaunchAgent ("Shipped: the web page" below,
ADR-008). IDEA_026 serves that page over HTTPS with Tailscale's certificate
("Over HTTPS" below, ADR-008 D19–D24). IDEA_027 is turning that page into a
mobile control panel: its increments 3, the plain-language panel, 4, the
home-screen app, 5, failure reasons, and 6, orphan classes and close host,
have shipped ("The control panel" below, ADR-009), and increment 7 is to
come. IDEA_030 lets the oracle start a new Claude window, Remote Control on,
in any registered project; its CLI core and shared launcher, the phone's
"New session" sheet and the dashboard's ``n`` have shipped ("Start a session"
below, ADR-009 D16). IDEA_057 moves the choice of the next session to the
oracle (ADR-027); its increment 1, the queue, ``session report`` and
``oracle next``, which decides and starts nothing, has shipped ("What runs
next" below), and so has increment 2, the watcher's chain step that starts it
("The chain step" below), and increment 2b, the plan's usage, its hold and
stalls ("Usage and stalls" below), increment 3, the chain on the phone ("The
chain on the phone" below), and increment 4, web push, which folds IDEA_013
in: every alert and chain notice reaches each phone that turned it on ("Web
push" below). IDEA_060 is the page talking to running sessions: reading
their conversation, sending to them, interrupting them and answering their
prompts. Its record, ADR-029, is accepted; its increment 1, a live window's
last message on its card and in its detail, has shipped ("Shipped: a
window's last message" below), and so has increment 2, the live
conversation view ("Shipped: a window's conversation" below), increment 3,
sending a message ("Shipped: sending to a window" below), increment 4's
interrupt and slash commands ("Shipped: stopping a turn and slash commands"
below), increment 5, answering a question ("Shipped: answering a question"
below), and increment 6, answering a permission prompt and the phone-rule
list ("Shipped: answering a permission prompt" below), and increment 7,
Claude Code drift in ``doctor`` ("Shipped: Claude Code drift in doctor"
below). All seven are built.

+---+----------------------------------------------------+-------------+
| # | Increment                                          | Status      |
+===+====================================================+=============+
| 1 | Home, project index, ``oracle projects`` commands, | **shipped** |
|   | auto-registration                                  |             |
+---+----------------------------------------------------+-------------+
| 2 | Attention sidecar and the ``Notification`` hook    | **shipped** |
+---+----------------------------------------------------+-------------+
| 3 | Read-only scan, ``classify``, ``recommend``,       | **shipped** |
|   | ``oracle list``                                    |             |
+---+----------------------------------------------------+-------------+
| 4 | Watcher, rising-edge de-dup ledger, notifier,      | **shipped** |
|   | ``watch``, ``notify-test``                         |             |
+---+----------------------------------------------------+-------------+
| 5 | Gate cache for recommendation detail               | **shipped** |
+---+----------------------------------------------------+-------------+
| 6 | launchd ``install`` / ``uninstall`` / ``status``   | **shipped** |
+---+----------------------------------------------------+-------------+
| 7 | Textual TUI behind the ``invariant[oracle]``       | **shipped** |
|   | extra, confirm-first actions                       |             |
+---+----------------------------------------------------+-------------+

Where it sits
-------------

.. mermaid::

   graph TD
       CLI[cli — invariant oracle …, init, hook, gated commands]
       HOST["hosts/claude_code"]

       subgraph oracle["oracle/"]
           HOME[home]
           INDEX[index]
           ATTN[attention]
           SCAN[scan]
           SIGNALS["signals / recommend"]
           WATCH[watcher]
           GATES[gates]
           NOTIFY[notify]
           LAUNCHD[launchd]
           DASH[dashboard]
           ACTIONS[actions]
           TUI["tui (Textual, the [oracle] extra)"]
           WEB["web (IDEA_023, ADR-008)"]
           PANEL["panel (IDEA_027, ADR-009)"]
           WEBPAGE[webpage]
           WEBACT["webactions (IDEA_023 inc 2; failure summary, IDEA_027 inc 5)"]
           WEBSVC["webservice (IDEA_023 inc 3)"]
           TLS["tls (IDEA_026)"]
           DEVICES[devices]
           CLOSEHOST["closehost (IDEA_027 inc 6)"]
           START["startsession (IDEA_030; inc 2: Starter, find_started; inc 3: Starter.again)"]
           BUILD["build (BUG_089)"]
           CHAIN["chain (IDEA_057, ADR-027 inc 1): decide"]
           CHAINSTEP["chainstep (ADR-027 inc 2, ruling 9; inc 2b: usage hold, stalls, release)"]
           USAGE["usage (ADR-027 inc 2b, ruling 10): plan_usage, hold"]
           PUSH["push (ADR-027 inc 4, ruling 17): web push"]
           TALK["talk (ADR-029 inc 1): SessionTalk, last_message"]
           REVIEWS["reviews (ADR-040 inc 3): Reviews, ReviewReader, verdict_view; ADR-043 inc 3: why a landing is named, each rule's title"]
       end

       subgraph core["core/"]
           STORE[store]
           MANIFEST[manifest]
           GIT[git]
           RULES[rules]
           PRIVACY[privacy]
           QUEUE["queue (ADR-027 D2)"]
           GUIDE["guidelines (ADR-012 D3)"]
       end

       DOMAINS["domains/ (session, pipeline)"]

       CLI --> HOME
       CLI --> INDEX
       CLI --> ATTN
       CLI --> SCAN
       CLI --> SIGNALS
       CLI -- reads the AttentionSignal left by --> HOST
       CLI --> WATCH
       CLI --> NOTIFY
       CLI -. injects ClaudeCodeProbe from .-> HOST
       CLI -. injects applescript_string from .-> HOST
       ATTN --> STORE
       INDEX --> STORE
       INDEX --> MANIFEST
       INDEX --> GIT
       SCAN --> DOMAINS
       SCAN --> INDEX
       SCAN --> ATTN
       SCAN --> STORE
       SCAN --> MANIFEST
       SCAN --> GIT
       SIGNALS --> SCAN
       WATCH --> SCAN
       WATCH --> SIGNALS
       WATCH --> INDEX
       WATCH --> NOTIFY
       CLI --> GATES
       WATCH --> GATES
       GATES --> SCAN
       GATES --> DOMAINS
       GATES --> STORE
       GATES --> MANIFEST
       GATES --> RULES
       GATES --> GIT
       GATES -- "reads turn_state (BUG_087)" --> SIGNALS
       SIGNALS -. reads the GateReport shape of .-> GATES
       CLI --> LAUNCHD
       LAUNCHD -. its plist runs oracle watch .-> WATCH
       CLI -. imports only inside oracle tui .-> TUI
       CLI --> DASH
       CLI --> ACTIONS
       CLI -. injects without_host_markers and the handoff launcher .-> HOST
       TUI --> DASH
       TUI --> ACTIONS
       DASH --> WATCH
       DASH --> SIGNALS
       DASH --> SCAN
       ACTIONS --> SIGNALS
       ACTIONS -- "reads a masked value from its recorded run, at perform time (BUG_093)" --> SCAN
       SCAN -- "masks what the project's patterns flag (BUG_093)" --> PRIVACY
       CLI --> WEB
       CLI --> DEVICES
       WEB --> DASH
       WEB --> DEVICES
       WEB --> WEBPAGE
       WEB --> PANEL
       WEB --> WATCH
       PANEL --> SCAN
       PANEL --> SIGNALS
       WEBPAGE --> WATCH
       DEVICES --> INDEX
       DEVICES --> HOME
       WEB --> WEBACT
       WEBACT --> ACTIONS
       WEBACT --> DEVICES
       WEBACT --> SCAN
       WEBACT --> HOME
       WEBACT --> SIGNALS
       WEBACT --> PANEL
       CLI --> WEBSVC
       LAUNCHD -. its second plist runs oracle web --wait .-> WEBSVC
       WEBSVC --> WEB
       WEBSVC --> DEVICES
       WEBSVC --> WEBACT
       WEBSVC --> SCAN
       WEBSVC --> INDEX
       CLI --> TLS
       WEBSVC --> TLS
       TLS --> WEB
       TLS --> HOME
       WEB -. serves the Served of .-> TLS
       CLI --> CLOSEHOST
       CLOSEHOST --> SCAN
       WEBACT -- "outcome_word: a close's last line to its code, for the audit (BUG_098)" --> CLOSEHOST
       CLI -. injects the record reader, ps, SIGTERM and the Terminal tab closer from .-> HOST
       CLI --> START
       START --> SCAN
       START --> GIT
       START --> DOMAINS
       CLI -. "opens the window, reads the names in use, through" .-> HOST
       WEBACT --> START
       PANEL --> START
       CLI -. "injects a Starter (its own prepare and launch) into" .-> WEBACT
       TUI --> START
       CLI -. "injects the same Starter into" .-> TUI
       SCAN -- "ScanCache.build: is this process older than the install?" --> BUILD
       BUILD --> RULES
       BUILD --> MANIFEST
       WEBSVC --> BUILD
       CLI -- "stamp for status and doctor; reexec through _oracle_restart" --> BUILD
       CLI -- "oracle next, chain start: decide, read_inputs, by_hand" --> CHAIN
       CHAIN -- "read_queue, queue_path: read only" --> QUEUE
       CHAIN -- "ROW_SESSION" --> SCAN
       CHAIN -- "read_inputs: the backlog; session_end: an ended session, inert" --> DOMAINS
       CLI -- "oracle next: QUEUED" --> QUEUE
       WATCH -- "the chain step, after the alerts" --> CHAINSTEP
       CHAINSTEP --> CHAIN
       CHAINSTEP -- "open_windows; job_window (ADR-038 D18)" --> START
       CHAINSTEP -- "policy_of: what follows from who made a start (ADR-038 D21)" --> STARTPOLICY["startpolicy"]
       CHAINSTEP -- "oracle/chain.json, locks/chain.lock" --> HOME
       CHAINSTEP --> NOTIFY
       CLI -- "oracle chain status, pause, resume, start; lost_jobs for the list and the page (ADR-038 D22)" --> CHAINSTEP
       WATCH -- "lost_jobs, handed to assess" --> CHAINSTEP
       CLI -. "injects ChainHands.look: one project scanned afresh before a reopen (ADR-038 D18)" .-> CHAINSTEP
       CLI -. "injects ChainHands: start-session's launch; domains/queue's begin, mark, fail" .-> CHAINSTEP
       CLI -- "hook statusline: record_usage; read_usage, weekly_max" --> USAGE
       USAGE -- "oracle/usage.json" --> HOME
       CHAINSTEP -- "hold, spent" --> USAGE
       CLI -- "oracle chain greenlight, continue, retry, close" --> CHAINSTEP
       CLI -. "injects the plan_usage reader; ChainHands' nudge (TmuxTyper, then TerminalTyper), close (close_host) and requeue" .-> CHAINSTEP
       CLI -. "parses the status line, installs it, types into a tab, through" .-> HOST
       CLI -- "_oracle_notifier: FanOutNotifier of the Mac and push; revoke: drop_device" --> PUSH
       CLI -. "injects the POST (_oracle_push_post: urllib_post)" .-> PUSH
       PUSH -- "PushNotifier is a Notifier; NobodyToNotify, Outcome" --> NOTIFY
       PUSH -- "web/push.json, locks/push.lock" --> HOME
       PUSH -- "a send skips an unpaired device" --> DEVICES
       WEB -- "the key and this device's subscription, subscribe, unsubscribe" --> PUSH
       WEB -- "each live window's last message, for the view (ADR-029 inc 1)" --> TALK
       CLI -. "injects SessionTalk (_oracle_talk: ClaudeCodeTalk) from" .-> HOST
       CLI -. "composes ReviewReader (_oracle_review_reader) and injects it into" .-> WEB
       WEB -- "Reviews.read, Reviews.verdicts (ADR-040 inc 3)" --> REVIEWS
       REVIEWS -- "InertStore: each project's sessions/ and pipelines/" --> STORE
       REVIEWS -- "the state root, oracle.reviews.days" --> MANIFEST
       REVIEWS -- "queue_path, read_queue: an overturn's follow-up, read only (ADR-043 inc 3)" --> QUEUE
       REVIEWS -- "pipeline.LANDINGS_KEY: the landing records a ruling is read from (ADR-043 inc 3)" --> DOMAINS
       REVIEWS -- "load: each rule's title, read only (ADR-043 inc 3)" --> GUIDE
       REVIEWS -- "all_rules, guidelines_in_store: the ids a ruleset is validated against, and its tree (ADR-043 inc 3)" --> RULES

**The dependency rule.** ``oracle/`` is a layer above ``domains/`` and below the
CLI. Nothing in ``core/``, ``domains/`` or ``adapters/`` imports it, and a test scans
those packages to enforce this. The engine therefore behaves identically
whether the oracle is used or not.

The SessionStart registration and the attention writes are both wired in the
CLI's ``hook`` command and not in ``hosts/claude_code``. That keeps the host
adapter free of the new layer: the host says what an event means, and the CLI
writes it (ADR-007 D6). A test scans ``hosts/`` for oracle imports, beside the
one that scans ``core/``, ``domains/`` and ``adapters/``.

Known gap: a host rooted in another repository (BUG_040)
--------------------------------------------------------

A host session is attributed to the project its hooks resolve, and its
transcript to the project directory it was started in. A host started in one
repository that works on a session of another therefore has its attention
record and transcript in the wrong project: it shows up there as an orphan
``host`` row, and the session it serves shows no host. This is documented, not
fixed; BUG_040 owns it. Close host is never offered on such a row: a host
another project's live session lists is marked ``claimed_elsewhere``, one whose
record ``cwd`` is not in the project is not ``rooted_here``, and ``oracle close-host`` refuses a host any live session lists at the moment it runs.
