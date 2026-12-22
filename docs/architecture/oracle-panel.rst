The oracle's mobile control panel
=================================

The design of record for the oracle web page as a mobile control panel
(IDEA_027). The decisions behind it are ADR-009's. The page it replaces, and
the server, transport and pairing it keeps, are in :doc:`oracle.md </architecture/oracle>`,
"Shipped: the web page". The person-facing setup is the guide's
:doc:`The oracle on your phone </guide/oracle-web>`.

**Status: increments 3 to 6 shipped.** The user approved the mockup on
2026-10-23. Increments 3 to 7 build it ("Increment plan" below). Increment
3, the plain-language panel, increment 4, the home-screen app, increment 5,
failure reasons, and increment 6, orphan classes and close host, are what
the page serves now; "As built in increment 3" to "As built in increment 6"
below record where they fill in what this page left open. Increment 7 is not
built. IDEA_030's increment 2 added the "New session" sheet and the
"Starting…" card ("7 · New session" and "As built in IDEA_030 increment 2"
below; ADR-009 D16). ADR-027's increment 3 added the chain: its cards under
Needs you, a chain line on each project's row, and the project Chain screen
("8 · Chain" and "As built for ADR-027 increment 3" below), built from this
page's tokens and components with no mockup round (ADR-027 ruling 16).
ADR-027's increment 4 added web push: a Notifications row at the end of the
overview, where this device turns the Mac's alerts and the chain's notices on
or off ("As built for ADR-027 increment 4" below; ruling 17), built the same
way. ADR-027's increment 5 put the backlog on the queue: a queue row now also
says an entry came from the backlog, what it serves and how its reproduction
went, and a reproducing start says so ("As built for ADR-027 increment 5"
below), with no new screen. ADR-029 (IDEA_060, accepted 2026-11-20) is the
page talking to running sessions, and all seven of its increments are
built: a live window's last message on its card, its leftover row and its
detail ("As built for ADR-029 increment 1" below), the Conversation screen
(increment 2), sending a message (increment 3), Stop and slash commands
(increment 4), answering a question (increment 5) and answering a permission
prompt with the Phone rules screen (increment 6), each in its "As built for
ADR-029" section below; increment 7, ``doctor``'s drift row, draws nothing on
the page ("Talking to sessions: the design of record" below). A "never
answers prompts" earlier on this page describes the panel before ADR-029
(:need:`DEC_ADR_029_D10`). ADR-031's
increment 4 (:need:`DEC_ADR_031_D13`) words a landed window that ends itself,
counts the windows kept open beside the chain and the day's starts, and says
the chain goes on beside a kept window ("As built for ADR-031 increment 4"
below), with no new screen, component or action. ADR-038's increment 2
withdraws the stall and landed-window buttons and shows a stuck session and
the waiting window ("As built for ADR-038 increment 2" below;
:need:`DEC_ADR_038_D7`); its ruling 15 says a job whose window is gone is
stuck, and its ruling 16 what an idle chain waits for ("As built for ADR-038 ruling 15" below; :need:`DEC_ADR_038_D22`).
ADR-043 (IDEA_095, accepted 2026-12-09, mockup
approved) redraws the overview, moves the Signatures, Notifications and
Phone rules blocks to a Settings screen and replaces the Recent reviews feed
with a Reviews screen ("The redesign of record (ADR-043)" below;
:need:`DEC_ADR_043_D10`). Its increment 2 is built: a signing request is
the first Needs you card and has a screen of its own, the header opens a
Settings screen holding the passkey, alert and phone rule rows, and "New
session…" sits at the head of Projects ("As built in ADR-043 increment 2"
below; :need:`DEC_ADR_043_I2`). Its increment 3 is built too: the overview
ends with the "Nothing here needs you" list, its Reviews and Leftovers rows;
the Reviews tile, the Recent reviews feed, its "New" chip and the browser's
store of opened landings are gone, from the Chain screen too; and the
Reviews screen names the landings worth a look and counts the rest by day
("As built in ADR-043 increment 3" below; :need:`DEC_ADR_043_I3`). Its
increment 4 is built too: a landing has a screen of its own, in plain words,
what did not pass first with the ruling it landed under, then what passed by
title with "Overturn…" in an opened row ("As built in ADR-043 increment 4"
below; :need:`DEC_ADR_043_I4`). Its
increment 5 is built too: a proposal's card and its Chain screen row offer
"Add to queue…", "Start now…" and "Dismiss…", ``invariant queue accept``
turns a proposed entry into an ordinary one where it stands, and past three
a project's proposals fold into one row ("As built in ADR-043 increment 5"
below; :need:`DEC_ADR_043_I5`). Its increment 6 is built too: every
remaining row and screen says what is asked and where to act, in plain
words; a session that reported it is stuck, and one whose docs are free,
offer Reply… on their one card; the weekly usage over its cap is no card;
Problems, Working and Idle fold past three; the Chain screen's queue folds
past three ("As built in ADR-043 increment 6" below; :need:`DEC_ADR_043_I6`).
ADR-042's increment 5 adds "Open in Terminal…" to
a session's detail, for a window that runs in a tmux session invariant
launched ("As built for ADR-042 increment 5" below;
:need:`DEC_ADR_042_I5`), with no new screen or component.

ADR-044 (IDEA_096, accepted 2026-12-22, mockup approved) adds the other ways
to settle a blocked decision to the signature screen and to a stuck
session's detail, and names on its card what stops it ("Every way to settle
it: the design of record (ADR-044)" below; :need:`DEC_ADR_044_D8`,
:need:`DEC_ADR_044_D9`). None of it is built.

ADR-045 (IDEA_097, accepted 2026-12-23, mockup approved) replaces this page by
a Next.js app that draws every project as a line, changes every setting and
reads every project's documents ("The line map: the design of record
(ADR-045)" below; :need:`DEC_ADR_045`). None of it is built, and this page is
served until the app can do everything it does (:need:`DEC_ADR_045_D17`).

**Visual reference.** The approved mockup is a private claude.ai artifact of
six 390-pixel-wide phone screens. The scratch files it was drawn from did not
outlive the session that made them. This page copies every value the build
needs, so it is the record: where it and the artifact disagree, this page
wins.

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/M8PBU7JKuUxbYmV6MLViKK (screens 1 to 6:
overview, session detail, confirm, destructive confirm, failed result,
leftovers).

Where it sits
-------------

The panel changes three modules and adds one. The wording table, the
grouping and the summary counts are pure functions of the ``assess`` document,
so they get a module of their own, ``oracle/panel``, which ``web.view`` calls.
It imports nothing that runs anything: no ``actions``, no ``webactions``, no
``hosts/``. The page renders what the view returns and holds no vocabulary
(ADR-009 D2, D3).

.. mermaid::

   graph TD
       CLI[cli — invariant oracle web]
       subgraph oracle["oracle/"]
           WEB["web (view, routes; inc 4, shipped: manifest, icons)"]
           PANEL["panel (inc 3, shipped: groups, summary, wording table)"]
           WEBPAGE["webpage (inc 3, shipped: cards, detail, sheets; inc 4, shipped: manifest, icon)"]
           WEBACT["webactions (inc 5, shipped: failure summariser; inc 6, shipped: close's outcome)"]
           ACTIONS[actions]
           DASH[dashboard]
           SIGNALS["signals / recommend (inc 6, shipped: orphan classes, close host)"]
           SCAN["scan (inc 6, shipped: rooted_here, claimed_elsewhere)"]
           START["startsession (IDEA_030 inc 2: Starter, find_started)"]
           CHAINVIEW["chainview (ADR-027 inc 3: ChainReader, offers, derive; ADR-031 inc 4: kept, start counts; ADR-043 inc 5: accept, add_item, dismiss)"]
           PUSH["push (ADR-027 inc 4: the key, this device's subscription)"]
           TALK["talk (ADR-029 inc 1: SessionTalk, last_message)"]
           REVIEWS["reviews (ADR-040 inc 3: Reviews, ReviewReader, verdict_view; ADR-043 inc 3: the standing verdict, why a landing is named, the commit not kept, each rule's title; inc 4: why a rule does not apply, apart from what it cites)"]
           REVACT["reviewactions (ADR-040 inc 4: Overturn…'s key, offers and step)"]
           ATTACH["attach (ADR-042 inc 5: Open in Terminal's key, offer and step)"]
           SIGNING["signing (ADR-037 inc 1: SigningPage)"]
       end
       CLI --> WEB
       WEB --> PANEL
       WEB --> WEBPAGE
       WEB --> WEBACT
       PANEL --> SCAN
       PANEL --> SIGNALS
       WEBACT --> PANEL
       WEBACT --> ACTIONS
       SIGNALS --> SCAN
       WEBACT --> START
       PANEL --> START
       CLI -. injects the Starter into .-> WEBACT
       CLI -. injects the ChainReader into .-> WEBACT
       CLI -. injects the session count into .-> CHAINVIEW
       WEBACT --> CHAINVIEW
       PANEL --> CHAINVIEW
       WEB -- "the Notifications row's facts; subscribe, unsubscribe" --> PUSH
       WEB -- "each live window's last message (ADR-029 inc 1)" --> TALK
       CLI -. injects SessionTalk into .-> WEB
       CLI -. injects the ReviewReader into .-> WEB
       WEB -- "the landings and one landing's verdicts (ADR-040 inc 3)" --> REVIEWS
       WEB -- "an opened landing's overturn keys (ADR-040 inc 4)" --> REVACT
       WEBACT -- "an overturn's step, derived from a fresh read (ADR-040 inc 4)" --> REVACT
       REVACT -- "the landing read again" --> REVIEWS
       REVACT -- "Derived" --> CHAINVIEW
       PANEL -- "a detail's Open in Terminal key (ADR-042 inc 5)" --> ATTACH
       WEBACT -- "an attach's step, derived from a fresh read (ADR-042 inc 5)" --> ATTACH
       ATTACH -- "Derived" --> CHAINVIEW
       ATTACH -- "row_key" --> SCAN
       CLI -. injects the ReviewReader into .-> WEBACT
       CLI -. injects the SigningPage into .-> WEB
       WEB -- "the signing read handed to panel.view (ADR-043 inc 2); register, sign, approve, decline (ADR-037)" --> SIGNING
       SIGNING -- "WORDS" --> PANEL

``webactions → panel`` is for the confirm's and the result's words: the
confirm sheet's title, sentence and button come from the same table as the
card's button, and the result's "Why" is worded by ``panel.why_words`` from
what ``webactions.evidence`` read in the output. The new arrows are ``web → panel``, ``panel → scan`` (for
``row_key`` and the row kinds), ``panel → signals`` (the signal kinds and
``recommend``'s step kinds) and ``webactions → panel``. IDEA_030 adds
``webactions → startsession`` (the ``Starter`` the CLI injects, and
``find_started``) and ``panel → startsession`` (``find_started`` and the ``start``
kind), both pure. As built, the panel
needs nothing from ``dashboard``, so the ``panel → dashboard`` arrow this page
first drew is not there, and ``web`` no longer reads ``scan`` or ``signals``
itself: the two arrows ``web → scan`` and ``web → signals`` went with the old
per-project view.
ADR-027's increment 3 adds ``webactions → chainview`` (the reader the CLI
injects, read for every state, confirm and action, and ``derive``) and
``panel → chainview`` (the action names only: the panel words the read it is
handed and reads nothing itself).
ADR-031's increment 4 adds no module arrow: the CLI hands the reader it
builds a ``sessions`` count (the one ``oracle chain status`` makes), so
``chainview`` counts a project's sessions without reading its records itself.
ADR-029's increment 1 adds ``web → talk``: the web server reads each live
window's last message through the ``SessionTalk`` the CLI injects and hands
the texts to ``panel.view``. The panel names which window each row's text is
read from (``excerpt_hosts``) and reads nothing itself, so there is no
``panel → talk`` arrow.
ADR-040's increment 3 adds ``web → reviews``: the web server reads the
landings through the ``Reviews`` port the CLI injects (``ReviewReader``)
and hands the read to ``panel.view``, which words it and reads nothing
itself, so there is no ``panel → reviews`` arrow either.
ADR-040's increment 4 adds ``reviewactions``, Overturn…'s key, offers and
step, with ``web → reviewactions`` (the keys an opened landing offers),
``webactions → reviewactions`` (the step derived for a confirm and again
for the action, from the landing read through the ``Reviews`` port the CLI
now also hands ``RemoteActions``), ``reviewactions → reviews`` and
``reviewactions → chainview`` (its ``Derived``, the shape a chain step has).
ADR-037's increment 1 added ``web → signing`` (the ``SigningPage`` the CLI
injects: its read and the signing routes) and ``signing → panel`` (the
words its answers use). Since ADR-043's increment 2 ``web`` hands that
read (``SigningPage.view``) to ``panel.view`` as ``signing``, as it hands
the chain's and the reviews', where before it set ``view.signing`` beside
the view the panel returned. The panel words the read, places each open
request's card under Needs you and returns ``view.signing`` with each
request's screen words; it reads nothing itself, so there is still no
``panel → signing`` arrow, which would close a cycle with ``signing →
panel``. No arrow is added or removed (:need:`DEC_ADR_043_I2`).
ADR-043's increment 3 adds no arrow inside ``oracle/``: the ``Reviews``
port's read grows by each landing's standing counts, why it is named and
whether its commit was kept, and ``web`` hands it to ``panel.view`` as
before. ``reviews`` gains two arrows out of ``oracle/``, both inward: to
``core/queue`` (``queue_path``, ``read_queue``, read only), where an
overturn's follow-up is found, and to ``domains/pipeline``
(``LANDINGS_KEY``, the evidence key of the landing records a ruling is read
from); it already read ``core/verdicts``. By the user's ruling of
2026-12-11 it also reads each rule's title from the project's ruleset:
``reviews → core/guidelines`` (``load``) and ``reviews → core/rules``
(``all_rules``, the rule ids the ruleset is validated against, and
``guidelines_in_store``, which tree holds it), both inward and read only.
The read carries the title, and ``reviewactions`` passes it into
Overturn…'s confirm with no new arrow. The panel still imports no
``reviews`` and opens no ruleset (:need:`DEC_ADR_043_I3`).
ADR-043's increment 4 adds no arrow: ``panel`` words each landing's screen
from the two reads it is handed, the state's (``view.reviews.landings``, its
head by the landing's id) and ``GET /api/review``'s (``landing_verdicts``,
its verdicts sorted into Did not pass and Passed), and ``webpage`` draws
them (:need:`DEC_ADR_043_I4`).
ADR-043's increment 5 adds no arrow: ``chainview`` offers three more
actions (``accept``, ``add_item``, ``dismiss``) and derives each one's
``invariant queue`` argv as it derives a move's, ``panel`` words them from the
action names it already reads, and ``webactions`` runs them through the
keyed confirm and act it runs every chain action through. The edit itself
is the new ``queue accept`` verb's, ``cli → domains/queue``, outside
``oracle/``; the oracle writes nothing (:need:`DEC_ADR_043_I5`).

Screens
-------

.. mermaid::

   stateDiagram-v2
       [*] --> Overview
       Overview --> Overview: tap a count (scroll to its group)
       Overview --> Chain: a project's "<n> more proposals from sessions" row (ADR-043 inc 5)
       Overview --> Detail: tap a card, or Details
       Overview --> Leftovers: Leftovers tile, or the leftovers card
       Overview --> Confirm: a card's primary button
       Detail --> Confirm: suggested step, or a More actions row
       Detail --> Destructive: a red More actions row (inc 7)
       Leftovers --> Destructive: Close… / Remove… (inc 6, 7)
       Confirm --> Result: Run
       Destructive --> Result: the red button
       Confirm --> Detail: Cancel
       Destructive --> Detail: Cancel
       Result --> Detail: Done
       Destructive --> Leftovers: Cancel (a close from the leftovers, inc 6)
       Result --> Leftovers: Done (a close from the leftovers, inc 6)
       Overview --> NewSession: New session… (the Projects head since ADR-043 inc 2), or a project's New session…
       NewSession --> NewSession: an edit (the Mac is asked again)
       NewSession --> Result: Start session
       NewSession --> Overview: Cancel
       Overview --> Result: a Starting… card
       Overview --> Chain: a project's row, or a chain card's Details
       Overview --> Confirm: a chain card's button (inc 3)
       Chain --> Confirm: up, down, Remove…, Start…, Pause or Resume chain…, Continue…
       Chain --> Confirm: a proposal's Add to queue…, Start now… or Dismiss… (ADR-043 inc 5)
       Chain --> Destructive: Retry…, Close… (a stalled chained start)
       Chain --> Confirm: Leave open… (a landed window, ruling 21)
       Chain --> Destructive: Close… (a landed window, ruling 21)
       Confirm --> Chain: Cancel (an action from the Chain screen)
       Destructive --> Chain: Cancel (an action from the Chain screen)
       Result --> Chain: Done (an action from the Chain screen)
       Detail --> Overview: back
       Leftovers --> Overview: back
       Chain --> Overview: back
       Overview --> Reviews: the Reviews row of "Nothing here needs you" (ADR-043 inc 3)
       Overview --> Leftovers: the Leftovers row of "Nothing here needs you" (ADR-043 inc 3)
       Chain --> Reviews: the Reviews row (ADR-043 inc 3)
       Reviews --> Reviews: a period opens in place; "<n> more" shows the rest
       Reviews --> Landing: a Worth a look card, or a landing of an opened period (ADR-043 inc 4)
       Landing --> Landing: a passed rule opens in place; "<n> more" shows the rest
       Landing --> Confirm: an opened rule's Overturn…, with its note (ADR-040 inc 4)
       Confirm --> Landing: Cancel (an overturn)
       Result --> Landing: Done (an overturn)
       Landing --> Reviews: back, to the place it was left at
       Reviews --> Overview: back
       Overview --> Signature: a signing request's card, or its Decline… (ADR-043 inc 2)
       Overview --> Overview: a signing request's Sign… (the passkey's own sheet)
       Signature --> Signature: Sign with your passkey, or Decline… and its note
       Signature --> Overview: back, or the request leaves the read
       Overview --> Settings: the header's Settings button (ADR-043 inc 2)
       Settings --> PhoneRules: the Phone rules row
       Settings --> Overview: back

The detail, leftovers and Chain screens are views inside the one page, not new
routes: they are drawn from the state document the page already polls, so
they refresh with it. Back to the overview, and since ADR-043 increment 4 back
to the Reviews screen, returns to the scroll position the person left.
The confirm, destructive confirm and result are bottom sheets over the
screen they were opened from.

1 · Overview
~~~~~~~~~~~~

.. ui:: Panel screen: Overview
   :id: UI_PANEL_OVERVIEW
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing the sessions grouped by what they need
   from you, with the counts and the leftovers. ``oracle/panel`` decides its
   words and ``oracle/webpage`` draws it.


Top to bottom, with 20 px between blocks and a 16 px side margin:

1. **Header.** "Sessions" as the title, and under it the freshness line: a
   7 px green dot and "Live · updated N s ago". When stale it reads "Stale ·
   updated N s ago" in red, with a red dot. On the right, a round 44 px
   Refresh button that reads at once; since ADR-043 increment 2 the Settings
   button stands before it ("Overview, redrawn" below).
2. **Summary strip.** Four equal tiles in one row: Need you (amber), Problems
   (red), Working (blue), Leftovers (grey). Each tile is a count over a
   label. The first three are anchor links to their group, the last opens
   the Leftovers screen. A count of 0 still shows, so the strip never moves.
   ADR-040 increment 3 added a fifth tile, Reviews, counting the landings
   this browser had not opened; ADR-043 increment 3 took it away again
   (:need:`DEC_ADR_043_I3`). The strip draws every
   tile alike from what the view gives it, with no test on a tile's id: it
   shows its ``count``, and a tile naming a screen (``opens``) opens it in
   place of following its anchor.
3. **Groups**, in order: Needs you, Problems, Working, Idle. Each has an
   uppercase heading in its accent colour. A group with no rows is not
   drawn. Idle has no tile and uses the compact card.
4. **Leftovers card**, last: "N leftovers to tidy", a one-line breakdown
   ("8 Claude windows with no session, 2 left-over folders") and a chevron.
   Not drawn when there are none. Since ADR-043 increment 3 it is the
   Leftovers row of "Nothing here needs you" ("Overview, redrawn" below).

A plain-HTTP warning, the watcher banner and a read error keep their place
under the header (oracle.md, "What the page shows").

**Notifications** (ADR-027 increment 4; on the Settings screen since
ADR-043 increment 2, "14 · Settings" below), the overview's last block, after
Projects: the section label "Notifications" and one 64 px list row, "Alerts
on this device" over a line that says what this device gets, and one pill,
"Turn on" or "Turn off", which acts at once (no confirm sheet: the browser's
own permission prompt is the confirm). Drawn whenever the Mac's page knows
about push, so a Mac that cannot send them says why, with no pill.

**Full card** (Needs you, Problems). From top to bottom:

- a meta row: the project name, uppercase, on the left, and the age of the
  condition ("4 min") on the right;
- the session's title: its name without the trailing id, else its task;
- one or more state chips (wording table, "States");
- an optional note line (secondary text), such as "Its Claude window closed.
  Fixing a bug." or the permission note;
- a button row: the primary button (blue, flexible width) and Details
  (92 px, secondary). A row with nothing to run shows only Details, full
  width. A row waiting for input gets "Reply…" (ADR-029 increment 3) and one
  waiting on a question the page read gets "Answer…" (increment 5), which
  open its conversation at the prompt (ADR-029 D10). A row waiting on a
  permission prompt, or on a question that cannot be read, shows no
  buttons, and the whole card opens the detail view (ADR-009 D8) until
  increment 6.

**Compact card** (Working, Idle). A single tappable row: the project
(uppercase), the title, and a line "``<phase>`` · active N min ago", with a
chevron. It opens the detail view.

2 · Session detail
~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Session detail
   :id: UI_PANEL_SESSION_DETAIL
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing one session: its lane and phase, its
   recent events and the steps it offers. ``oracle/panel`` decides its words
   and ``oracle/webpage`` draws it.


1. A back link, "‹ Sessions", 44 px tall.
2. The kicker "``<project>`` · ``<lane>``" (uppercase), the title (28 px), and the
   state chips with ages ("Paused 3 h").
3. **What is going on**: a card with one to three plain sentences composed
   from the wording table. Example: "The last test run had 52 failures. The
   Claude window working on it closed 3 hours ago, so nothing is happening
   until you resume it."
4. **Suggested next step**: the step's name ("Re-run the tests"), one
   sentence on what it does and does not touch, then the 48 px primary
   button and a 48 px square Copy button.
5. **More actions**: a grouped list of 56 px rows, each a title and a
   one-line consequence, with a chevron. "Resume in a new Claude window"
   (Opens Terminal on your Mac) from increment 3. From increment 7, the red
   rows: "Abandon session" (Keeps its folder and branch) and "Remove its
   folder and branch" (Deletes unmerged work). A row is shown only when its
   action is allowed on this row now.
6. **Recent**: dated events of this session, newest first, as "``<event>``" and
   a local time on the right. Only events with a recorded time (ADR-009 D4).
7. **Technical details**, closed by default. Session id, state and lane
   ("Session 4b7b00c1 · state isolated · lane bugfix:fixing"), the worktree
   path in a horizontal scroller, and the host id with its pid or "process
   id not recorded". This is the only place engine names appear.

3 · Confirm (a safe step)
~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Confirm (a safe step)
   :id: UI_PANEL_CONFIRM_SAFE
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing the sheet that confirms a safe step, with
   the exact command. ``oracle/panel`` decides its words and ``oracle/webpage``
   draws it.


A bottom sheet with a 24 px top radius, over the dimmed screen (28 %
opacity of the content behind):

1. A grabber, 36 by 5 px.
2. The title, a question ("Re-run the tests?"), 22 px bold, and one
   sentence: "Runs the tests this session last ran in Heap, in its own folder
   and with its own settings, and records the result. Nothing is changed or
   deleted."
3. **Command** block: an uppercase "Command" label with a Copy button on
   the right, the command in 15 px monospace (horizontal scroller), and the
   place in plain words: "In Heap › session folder 4b7b00c1".
4. A closed toggle, "Exact folder and environment": the exact ``cwd`` (in a
   scroller), each added variable as ``NAME=value``, and "Runs as you on the
   Mac, without the marks of any Claude window." A value the project's
   privacy patterns flag is shown masked, followed by "(masked; the
   session's recorded value is used when it runs)", and the Command block's
   line is then a comment, "# Not runnable as shown, NAME masked: …"
   (BUG_093).
5. The Run button (primary, 52 px, named for the deed: "Run tests") over
   Cancel (secondary, 52 px). Cancel holds focus when the sheet opens.
6. "This confirm expires in M:SS", counting down from the nonce's 120 s.
   At zero, Run is disabled and the line becomes "This confirm expired.
   Look again".

A terminal step adds "Opens Terminal on your Mac" to its sentence and
shows the launch line inside the toggle.

4 · Confirm (a destructive step)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Confirm (a destructive step)
   :id: UI_PANEL_CONFIRM_DESTRUCTIVE
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing the sheet that confirms a destructive
   step, its facts checked again when pressed. ``oracle/panel`` decides its
   words and ``oracle/webpage`` draws it.


As screen 3, except:

1. The sentence ends with the cost: "Ends this session and deletes its work
   that was never merged. This cannot be undone."
2. **This deletes**: a red-ground panel listing each thing that goes, one
   line each, counted from a fresh read: "The session folder
   Heap-wt-4b7b00c1", "The branch session/4b7b00c1, with 3 commits not on
   main", "2 changed files that were never committed".
3. **Checked just now**: "No Claude window is using this session" and
   "Checked again the moment you press Remove".
4. The exact command behind a closed "Exact command" toggle.
5. Cancel first, then the red button named for the deed ("Remove folder and
   branch").
6. The expiry line, as screen 3.

5 · Result (failed)
~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Result (failed)
   :id: UI_PANEL_RESULT_FAILED
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing a step that failed, worded from
   invariant's own line. ``oracle/panel`` decides its words and
   ``oracle/webpage`` draws it.


1. A 40 px round red mark with a cross, the headline ("The tests did not
   start", 20 px bold), and under it "``<step>`` · stopped after N s".
2. **Why**: one sentence (ADR-009 D9).
3. **Show full output**, closed: the output's tail in 12 px monospace,
   ``white-space: pre``, at most 160 px tall, scrolling inside.
4. Done (secondary, 52 px), which returns to the detail view.

A successful result uses the same sheet with a green tick, "Done in N s" and
the same output toggle. A terminal step's result says "Opened in a new
window" or why it was not seen alive.

6 · Leftovers
~~~~~~~~~~~~~

.. ui:: Panel screen: Leftovers
   :id: UI_PANEL_LEFTOVERS
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing left-over Claude windows and folders, and
   closing them. ``oracle/panel`` decides its words and ``oracle/webpage``
   draws it.


1. Back link, title "Leftovers", and "Things that outlived their session.
   None of them needs you; tidy them when you like."
2. **Claude windows with no session**, with its count: 64 px rows of
   "``<project>`` · idle 2 days" over "Still open on the Mac · window 27885f4e",
   each with a "Close…" pill (increment 6). The first three show, then
   "Show N more".
3. **Left-over folders**, with its count: "``<project>`` · session 0c269de4"
   over "Abandoned · 1 commit not on main", with "Remove…": red-tinted when
   it holds unmerged work, grey when it holds none (increment 7).
4. A note card: "Close and Remove always ask first, show what goes, and
   check again that nothing is using it the moment you confirm."

As built in increment 6, a Claude window's row carries its pill when its
step is one the panel runs: "Close…" for a host every close guard lets go,
"Attach…" for an unmanaged one that is the only live window the one
session here without a window could take. A row with nothing to run has no
pill, and the folders have none until increment 7. A live leftover or
unmanaged window that fails a close guard says which on its row, after the
window: "Still open on the Mac · window 27885f4e · cannot close from here:
invariant could not read its folder" (BUG_099). A live window that
inherited Claude's markers from its Terminal.app (IDEA_035) says so last:
"… · Terminal.app needs a restart: quit it fully and relaunch it from the
Dock".

7 · New session (IDEA_030)
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: New session (IDEA_030)
   :id: UI_PANEL_NEW_SESSION
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing starting a new session in a registered
   project. ``oracle/panel`` decides its words and ``oracle/webpage`` draws it.


A bottom sheet, built like screen 3, opened by "New session…" in the
overview's top bar (left of Refresh; 44 px tall, radius 22, ``surface-button``,
15 px semibold; hidden on the detail and leftovers screens and on a page that
cannot act) or by a project's "New session…" pill in the **Projects**
section, the overview's last block: one 64 px list row per registered project,
its name over "N open sessions", and the pill. The pill opens the sheet with
that project chosen; the top bar's chooses the first. Open means not ended,
not "a Claude window is attached": the count is every session row of the
project, so it equals the sum of that project's cards in Needs you, Problems,
Working and Idle. When any of them has no live host (its host ended, or its
card reads "Paused": ``parked`` or ``host_gone``), the line adds " · N paused",
as in "2 open sessions · 1 paused" (BUG_092). A session waiting on its
background work has a live host and is not paused.

1. Grabber, the title "Start a new session?", and the sentence "A new
   Terminal window on the Mac runs Claude with Remote Control in ``<project>``'s
   main folder."
2. **Project**: a picker of the registered projects, the snapshot's list.
3. **Name**: the label, a text field holding the time label ("1026-0049")
   until edited, and under it the full name in 13 px monospace, "Remote
   Control name: invariant-1026-0049".
4. **First message (optional)**: a three-line text area, and the note
   "Claude starts with this message. Leave it empty to start without one."
   Then **Model (optional)** (ADR-030 D6): a text field like the label's,
   placeholder "Leave it empty for the default.", and under it "Runs on
   ``<model>``", the model the Mac's answer says the window runs on. A blank
   field is not sent, so the Mac answers with the configured model; the nonce
   binds the model shown, and the effort level the Mac's answer carries
   (ADR-039 D4), which the command block shows as ``--effort``.
5. **Checked just now**: an inset block, "N Claude windows already open here"
   (or "No Claude window is open here") and "Main folder has uncommitted
   changes (N files)" (or "has no uncommitted changes", or "Could not tell
   …"). Neither blocks.
6. A refusal, when the Mac refuses what the fields say: one red line, "Not
   run: ``<reason>``". The fields keep what was typed.
7. A closed toggle, "Exact command and folder": the Command block (the
   ``claude`` line with the first message quoted, Copy, "In ``<project>`` › main
   checkout") and the folder.
8. "Start session" (primary, 52 px) over Cancel, which holds focus, and the
   expiry line.

Fields are 16 px (so iOS does not zoom), at least 44 px tall and the sheet's
full width. Each edit disables "Start session" and asks the Mac again 400 ms
after the typing stops; the answer refills the name, the facts and the
command in place and re-arms the button with a new nonce. What is posted is
always what the sheet shows.

**The Starting… card.** After "Start session", the result sheet shows the
start like any action ("Running…", then "Opened in a new window" and "Pick
it up from Remote Control on your phone as ``<name>``."). On the overview the
start is a compact card at the top of **Working**: the project, the name, and
"Starting…". Tapping it opens the start's result. Once a scan sees a live
Claude window launched by that name, the card is gone and the window's own
row is drawn there instead, titled by the name; its detail says "Claude is
running in a new window on the Mac. Pick it up from Remote Control on your
phone as ``<name>``." A window not seen a minute after the start, or a launch
that failed, turns the card into a failure: a red "Did not start" chip and
the reason, and tapping it opens the failed result (screen 5) with that
reason under "Why".

8 · Chain (ADR-027 increment 3)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Chain
   :id: UI_PANEL_CHAIN
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing one project's chain: what it is doing,
   the chained start it follows, the proposals and the queue, each with the
   actions it offers now. ``oracle/panel`` decides its words from
   ``oracle/chainview``'s read and ``oracle/webpage`` draws it.


Opened from a project's row under **Projects** (its text is the button; New
session… keeps its pill) or from a chain card's Details. Top to bottom, the
detail screen's spacing (18 px between blocks):

1. The freshness line, then the back link, "‹ Sessions", 44 px tall.
2. The kicker "Chain" (uppercase), the project's name as the 28 px title,
   and one status chip: "Running Q4" or "Starting Q4" (working tone),
   "Paused" or "Held" (needs), "Waiting" or "Idle" (idle), "Cannot be read"
   (problem).
3. **What is going on**: a card with one sentence for the status and, when
   the page may act, one button: "Resume chain…" (primary) while paused,
   else "Pause chain…" (secondary). The sentence for a pause says who paused
   it, never the raw reason, which is under Technical details.
4. **Now**, while the chain follows a start: a card with the label "Now",
   "Q4 · <ref>" as the step name (17 px semibold) and its line ("Running in a
   window on the Mac", "Opening its window on the Mac", or the stall:
   "Stalled at a usage limit · nudged 30 min ago"). With a recorded stall the
   buttons "Continue…" (primary), "Retry…" and "Close…" (secondary) follow,
   in a row that wraps.
   While the chain follows no start but the window of the last one that
   landed is still open (ruling 21), Now shows that window instead: "Q4 ·
   <ref>" and its line ("Landed · asked whether its window may close",
   "Landed · ending its own window", "Landed · work is still running in its
   window; the chain waits until it finishes"), and, once its notice was
   sent, "Close…" (primary) and "Leave open…" (secondary). A window that
   ended itself, and a window the user keeps, are not shown (ADR-031 D13).
   While the chain follows nothing, is not paused and has a runnable queued
   entry (ADR-042 increment 3, :need:`DEC_ADR_042_D11`), Now carries a
   "Start…" button (primary) for that first runnable entry: on its
   own card, "Nothing is running" over "No session runs in <project>; the
   queued work starts when you start it", or after the landed or waiting
   window's line. The confirm is the Start confirm, and the step it runs is
   ``invariant oracle chain start <project> --entry Q<n>``.
5. **Proposed**: a list of 64 px rows, the proposal's ref (or a backlog
   item's title) over where it came from, each with a "Start…" pill. Since
   ADR-043 increment 5 each row is the title over the proposal card's note,
   with "Add to queue…", "Start now…" and "Dismiss…" in place of "Start…"
   ("As built in ADR-043 increment 5").
6. **Queue**: a list row per queued entry, in order: "Q5 · <ref>" (16 px),
   a secondary line ("Offered, never started on its own · Triage of Q3 ·
   Added by you", or, for an entry the backlog mirror wrote, "Serves IDEA_60
   · Reproduction saw nothing (1 of 2 runs) · Added from the backlog", or,
   for an entry that waits, "Waits on Q215, Q216, IDEA_81 · Added by you"),
   the brief in at most two lines, then, right-aligned and
   wrapping under the text when the row is narrow, a 44 px icon button with
   a chevron up, one with a chevron down, and the "Remove…" pill. The first
   queued entry has no up and the last no down; an entry another queued
   entry waits on has no "Remove…" (ADR-027 ruling 22). An empty queue is one row,
   "Nothing is queued."
7. **Reviews** (ADR-043 increment 3, where ADR-040 increment 3 drew this
   project's review cards): one 64 px row, "Reviews" over the overview's
   Reviews line, with a chevron, opening the Reviews screen, while the
   reviews are read.
8. **Recent**: this device's chain actions in this project, "<deed>:
   <result>" with the local time, as a session's Recent.
9. **Technical details**, closed: the chained start's id, state, session
   and window name, the pause's who, when and reason, the last five done or
   failed entries with a failure's reason, and a ledger or queue error.

Every button opens the confirm sheet (screen 3), or the destructive one for
Retry and Close (screen 4), over the Chain screen; Cancel and Done return to
it. A refresh redraws it in place; when its project is gone from the read it
falls back to the overview.

**The cards under Needs you** are full cards (screen 1) with the kicker the
project's name and one needs chip: "Proposed" with "Start…" (since ADR-043
increment 5 "Proposed by a session" with Add to queue…, Start now…, Dismiss…
and Details in a two-column grid, three per project, "As built in ADR-043
increment 5"); "Still stalled"
or "Not nudged" with "Continue…", "Retry…" and "Close…" and Details in a
two-column grid; "Window open" with "Close…" and "Leave open…" (a landed
window the oracle could not settle, ruling 21); "Chain paused" with "Resume
chain…"; and one card for every
project, kicker "Every project", "Held" with "Go ahead…" while the weekly
reading is unknown (over the cap it was a card with no button until
ADR-043 increment 6, ruling 14: now the held projects' chain lines say it). A chain card's
Details opens its project's Chain screen; the usage card's opens a detail
view with the reading under Technical details.

Components
----------

+--------------------+-------------------------------------+-------------+
| Component          | Size and shape                      | Used on     |
+====================+=====================================+=============+
| Freshness line     | 13 px, 7 px dot (6 px gap)          | 1           |
+--------------------+-------------------------------------+-------------+
| Icon button        | 44 × 44, radius 22,                 | 1 (refresh) |
|                    | ``surface-button``                  |             |
+--------------------+-------------------------------------+-------------+
| Summary tile       | grid of 4, gap 8; padding 10 × 8,   | 1           |
|                    | radius 14, min height 44; count     |             |
|                    | 24/28 bold, label 12 semibold; a    |             |
|                    | grid of 5 with the Reviews tile,    |             |
|                    | padding 10 × 6, label unwrapped     |             |
+--------------------+-------------------------------------+-------------+
| Group heading      | 13 px semibold, uppercase, tracking | 1, 2, 6     |
|                    | 0.6 px, accent colour               |             |
+--------------------+-------------------------------------+-------------+
| Card               | ``surface-card``, radius 18,        | 1, 2        |
|                    | padding 14 × 16, inner gap 8        |             |
+--------------------+-------------------------------------+-------------+
| Quiet card         | ``surface-quiet``, 1 px ``border``, | 1, 2, 6     |
|                    | radius 18                           |             |
+--------------------+-------------------------------------+-------------+
| State chip         | 13 px semibold, padding 4 × 10,     | 1, 2        |
|                    | radius 10, tinted ground and accent |             |
|                    | text                                |             |
+--------------------+-------------------------------------+-------------+
| Primary button     | ``accent-primary``, white text,     | 1, 2, 3     |
|                    | radius 12, height 44 (card), 48     |             |
|                    | (detail); 52 and radius 14 in a     |             |
|                    | sheet; 16/17 px semibold            |             |
+--------------------+-------------------------------------+-------------+
| Secondary button   | ``surface-button`` (card) or        | all         |
|                    | ``surface-pill`` (sheet), same      |             |
|                    | sizes                               |             |
+--------------------+-------------------------------------+-------------+
| Destructive button | ``accent-destructive``, white text, | 4           |
|                    | 52 px, radius 14                    |             |
+--------------------+-------------------------------------+-------------+
| Pill button        | visible 36 px tall, padding 0 × 14, | 6           |
|                    | radius 10, 15 px semibold; hit area |             |
|                    | padded to 44 (ADR-009 D12)          |             |
+--------------------+-------------------------------------+-------------+
| List row           | min height 56 (actions, a landing's | 2, 6, 12,   |
|                    | passed rules) or 64 (leftovers, a   | 13          |
|                    | period's landings),                 |             |
|                    | padding 0 or 10 × 16,               |             |
|                    | 1 px ``border`` between rows        |             |
+--------------------+-------------------------------------+-------------+
| Disclosure         | ``<details>``, summary min height   | 2, 3, 4, 5  |
|                    | 44 to 52, 14 to 15 px semibold      |             |
|                    | ``text-tertiary``                   |             |
+--------------------+-------------------------------------+-------------+
| Bottom sheet       | ``surface-sheet``, top radius 24,   | 3, 4, 5     |
|                    | padding 10 × 16 × 34 plus the       |             |
|                    | bottom safe area, gap 16; grabber   |             |
|                    | 36 × 5, radius 3, ``grabber``       |             |
+--------------------+-------------------------------------+-------------+
| Inset block        | ``surface-inset`` (or               | 3, 4, 5     |
|                    | ``tint-problem`` for "This          |             |
|                    | deletes"), radius 14, padding 12 ×  |             |
|                    | 14                                  |             |
+--------------------+-------------------------------------+-------------+
| Monospace value    | ``ui-monospace, Menlo, monospace``, | 2, 3, 4, 5  |
|                    | 13 to 15 px, single-line scroller   |             |
|                    | or separator wrap (ADR-009 D12)     |             |
+--------------------+-------------------------------------+-------------+
| Back link          | 44 px tall, 17 px, ``link``,        | 2, 6, 8     |
|                    | chevron 20 px                       |             |
+--------------------+-------------------------------------+-------------+
| Entry controls     | the icon button (44 × 44, a 20 px   | 8           |
| (inc 3)            | chevron up or down) and the pill,   |             |
|                    | gap 8, right-aligned, wrapping      |             |
|                    | under the row's text                |             |
+--------------------+-------------------------------------+-------------+
| Card button grid   | the card's buttons in two columns,  | 1           |
| (inc 3)            | gap 8, for a card with more than    |             |
|                    | one action                          |             |
+--------------------+-------------------------------------+-------------+

Icons are inline SVG, 18 to 20 px, stroke 2 (2.2 for the back chevron, 2.4
for the result's cross), round caps and joins: refresh, chevron right,
chevron left, chevron down, chevron up (inc 3), copy, cross, tick.

Tokens
------

The values are the mockup's, exactly. The page declares them once, as CSS
custom properties.

Colour
~~~~~~

+------------------------+----------------------+----------------------+
| Token                  | Value                | Use                  |
+========================+======================+======================+
| ``bg``                 | ``#0B0C0E``          | page ground          |
+------------------------+----------------------+----------------------+
| ``bg-under-sheet``     | ``#050506``          | ground behind an     |
|                        |                      | open sheet           |
+------------------------+----------------------+----------------------+
| ``surface-card``       | ``#16181B``          | cards, list groups   |
+------------------------+----------------------+----------------------+
| ``surface-quiet``      | ``#121417``          | the leftovers card,  |
|                        |                      | Technical details,   |
|                        |                      | the note card        |
+------------------------+----------------------+----------------------+
| ``surface-sheet``      | ``#17191C``          | bottom sheets        |
+------------------------+----------------------+----------------------+
| ``surface-inset``      | ``#0F1113``          | command block, Why,  |
|                        |                      | full output, Checked |
|                        |                      | just now             |
+------------------------+----------------------+----------------------+
| ``surface-button``     | ``#1F2226``          | icon button,         |
|                        |                      | Details, Copy        |
|                        |                      | (detail)             |
+------------------------+----------------------+----------------------+
| ``surface-pill``       | ``#23262A``          | Cancel, Done, Copy   |
|                        |                      | (sheet), grey pills, |
|                        |                      | Paused chip ground   |
+------------------------+----------------------+----------------------+
| ``tile-idle``          | ``#1A1C1F``          | Leftovers tile       |
|                        |                      | ground               |
+------------------------+----------------------+----------------------+
| ``border``             | ``#24272B``          | row separators,      |
|                        |                      | quiet-card border    |
+------------------------+----------------------+----------------------+
| ``grabber``            | ``#3A3E44``          | sheet grabber        |
+------------------------+----------------------+----------------------+
| ``text``               | ``#F2F3F5``          | primary text         |
+------------------------+----------------------+----------------------+
| ``text-secondary``     | ``#A4AAB0``          | meta, notes, labels  |
+------------------------+----------------------+----------------------+
| ``text-tertiary``      | ``#C4C9CE``          | sheet sentences,     |
|                        |                      | grey chip text,      |
|                        |                      | disclosure summaries |
+------------------------+----------------------+----------------------+
| ``chevron``            | ``#8A9097``          | list chevrons        |
+------------------------+----------------------+----------------------+
| ``link``               | ``#8FC1FF``          | back link, Show N    |
|                        |                      | more (hover/pressed  |
|                        |                      | ``#B9D8FF``)         |
+------------------------+----------------------+----------------------+
| ``live``               | ``#4ADE80``          | the freshness dot    |
|                        |                      | when fresh, a passed |
|                        |                      | rule's "Pass"        |
+------------------------+----------------------+----------------------+
| ``accent-needs``       | ``#FFC266`` on       | Need you             |
|                        | ``tile-needs``       |                      |
|                        | ``#2B2114``, chip    |                      |
|                        | ``#3A2A12``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-problem``     | ``#FF8F85`` on       | Problems,            |
|                        | ``tile-problem``     | destructive text,    |
|                        | ``#2A1716``, chip    | This deletes ground  |
|                        | ``#3A1A18``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-working``     | ``#8FC1FF`` on       | Working              |
|                        | ``tile-working``     |                      |
|                        | ``#14202D``, chip    |                      |
|                        | ``#142436``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-idle``        | ``#C4C9CE`` on       | Idle, Leftovers      |
|                        | ``tile-idle``        |                      |
|                        | ``#1A1C1F``, chip    |                      |
|                        | ``#23262A``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-primary``     | ``#2563EB``          | primary buttons      |
+------------------------+----------------------+----------------------+
| ``accent-destructive`` | ``#B91C1C``          | the destructive      |
|                        |                      | button               |
+------------------------+----------------------+----------------------+

The stale freshness line and its dot use ``accent-problem``. The success tick
uses ``live`` on a ``#13261A`` ground; the mockup draws no success sheet, so
this one pairing is derived.

Type
~~~~

System fonts only: ``-apple-system, system-ui, "Segoe UI", sans-serif``;
monospace ``ui-monospace, Menlo, monospace``.

+------------------+------------------+-----------+------------------+
| Role             | Size / line      | Weight    | Notes            |
|                  | height           |           |                  |
+==================+==================+===========+==================+
| Overview title   | 32 / 38          | 700       | tracking −0.4 px |
+------------------+------------------+-----------+------------------+
| Detail and       | 28 / 34          | 700       | tracking −0.3 px |
| leftovers title  |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Sheet title      | 22 / 28          | 700       |                  |
+------------------+------------------+-----------+------------------+
| Result headline  | 20 / 26          | 700       |                  |
+------------------+------------------+-----------+------------------+
| Tile count       | 24 / 28          | 700       |                  |
+------------------+------------------+-----------+------------------+
| Card title, step | 17 / 22          | 600       |                  |
| name             |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Back link, sheet | 17               | 400 / 600 |                  |
| buttons          |                  |           |                  |
+------------------+------------------+-----------+------------------+
| List row title,  | 16               | 400 / 600 |                  |
| card buttons     |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Body sentence    | 15 / 22          | 400       |                  |
+------------------+------------------+-----------+------------------+
| Note, secondary  | 14 / 20          | 400       |                  |
| line             |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Chip, freshness, | 13               | 600 / 400 |                  |
| meta value       |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Labels           | 12 to 13         | 600       | tracking 0.4 to  |
| (uppercase)      |                  |           | 0.6 px           |
+------------------+------------------+-----------+------------------+
| Full output      | 12 / 18          | 400       | monospace        |
+------------------+------------------+-----------+------------------+

Space, radius, size
~~~~~~~~~~~~~~~~~~~

- Side margin 16. Gaps: 20 between overview blocks, 18 on detail and
  leftovers, 16 inside a sheet, 10 between cards of a group, 8 inside a
  card.
- Radii: 28 phone frame (mockup only), 24 sheet top, 18 card, 14 tile,
  inset block and sheet button, 12 card button, 10 chip and pill, 8 the
  small Copy.
- Safe areas: the page pads by ``env(safe-area-inset-*)`` (top 58 and bottom
  34 in the mockup's 390 × 844 frame, which are the inset plus the margin).
  A sheet adds the bottom inset to its own 34 px.
- Minimum hit area 44 × 44 for every control (ADR-009 D12).

Wording
-------

One table in ``oracle/panel``, and the only place these strings are spelled
(ADR-009 D3). Buttons are sentence case. A button that opens a confirm ends
with "…". A button that acts is named for the deed.

Groups and tiles
~~~~~~~~~~~~~~~~

+-----------+-----------+------------+---------------------------------+
| Group     | Heading   | Tile label | Who is in it                    |
+===========+===========+============+=================================+
| needs     | Needs you | Need you   | ``waiting`` (permission,        |
|           |           |            | question, input); ``finished``  |
|           |           |            | (reviewed, ready);              |
|           |           |            | ``docs_granted`` (ADR-014 D5,   |
|           |           |            | increment 4b); ``stuck`` with   |
|           |           |            | cause ``reported`` (ADR-043     |
|           |           |            | increment 6)                    |
+-----------+-----------+------------+---------------------------------+
| problems  | Problems  | Problems   | the oracle itself when it is    |
|           |           |            | older than the installed        |
|           |           |            | invariant (one card, first,     |
|           |           |            | BUG_089); ``error`` (tests,     |
|           |           |            | degraded, scan);                |
|           |           |            | ``gate_blocked``; ``stuck``     |
|           |           |            | but a report;                   |
|           |           |            | ``host_gone``; ``stranded``     |
+-----------+-----------+------------+---------------------------------+
| working   | Working   | Working    | the row's ``turn_state`` is     |
|           |           |            | ``busy`` (the current host is   |
|           |           |            | mid-turn and working,           |
|           |           |            | ``signals.turn_state``,         |
|           |           |            | BUG_087) or ``background`` (its |
|           |           |            | turn ended while work it        |
|           |           |            | started in the background runs  |
|           |           |            | on, BUG_094), nothing above     |
+-----------+-----------+------------+---------------------------------+
| idle      | Idle      | (no tile)  | every other live session:       |
|           |           |            | ``your_turn``, ``parked``,      |
|           |           |            | ``teardown_pending``, no signal |
+-----------+-----------+------------+---------------------------------+
| leftovers | Leftovers | Leftovers  | ``orphan_host`` and             |
|           |           |            | ``leaked_worktree`` rows with   |
|           |           |            | no alert                        |
+-----------+-----------+------------+---------------------------------+

States (chips and sentences)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

+----------------------+-------------------+---------+-------------------+
| Fact                 | Chip              | Tone    | Sentence for      |
|                      |                   |         | "What is going    |
|                      |                   |         | on"               |
+======================+===================+=========+===================+
| ``waiting``,         | Waiting for your  | needs   | Claude asked for  |
| permission           | permission        |         | permission N min  |
|                      |                   |         | ago. Answer it    |
|                      |                   |         | here or on the    |
|                      |                   |         | Mac.              |
+----------------------+-------------------+---------+-------------------+
| ``waiting``,         | Waiting for your  | needs   | Claude asked you  |
| question             | answer            |         | a question N min  |
|                      |                   |         | ago. Answer it    |
|                      |                   |         | here or on the    |
|                      |                   |         | Mac.              |
+----------------------+-------------------+---------+-------------------+
| ``waiting``, input   | Waiting for you   | needs   | Claude is waiting |
| (only Claude Code's  |                   |         | for your next     |
| own status says it   |                   |         | message.          |
| waits, BUG_087)      |                   |         |                   |
+----------------------+-------------------+---------+-------------------+
| ``finished``,        | Finished, ready   | needs   | The review checks |
| reviewed             | to merge          |         | passed. It can be |
|                      |                   |         | merged.           |
+----------------------+-------------------+---------+-------------------+
| ``finished``, ready  | Finished, ready   | needs   | Its plan is       |
|                      | for review        |         | complete and its  |
|                      |                   |         | lane has landed.  |
|                      |                   |         | It is ready for   |
|                      |                   |         | the review        |
|                      |                   |         | checks.           |
+----------------------+-------------------+---------+-------------------+
| ``docs_granted``     | Its docs are      | needs   | The docs it was   |
| (ADR-014 D5,         | free, go on       |         | waiting for are   |
| increment 4b)        |                   |         | now its own. Tell |
|                      |                   |         | Claude to go on:  |
|                      |                   |         | it reads them     |
|                      |                   |         | again before it   |
|                      |                   |         | designs.          |
+----------------------+-------------------+---------+-------------------+
| ``docs_queued``      | Waiting for the   | idle    | Another session   |
| (a marker)           | docs              |         | is working on the |
|                      |                   |         | docs it needs. It |
|                      |                   |         | goes next when    |
|                      |                   |         | they finish.      |
+----------------------+-------------------+---------+-------------------+
| ``error``, tests     | N tests failing   | problem | The last test run |
|                      | (else Tests       |         | had N failures.   |
|                      | failing)          |         |                   |
+----------------------+-------------------+---------+-------------------+
| ``gate_blocked``     | Blocked by a      | problem | A check refused   |
|                      | check             |         | the last step:    |
|                      |                   |         | <rule, in plain   |
|                      |                   |         | words where the   |
|                      |                   |         | table knows it>.  |
+----------------------+-------------------+---------+-------------------+
| ``stuck``            | No progress for N | problem | Claude has been   |
|                      | min               |         | working for N min |
|                      |                   |         | with no sign of   |
|                      |                   |         | progress.         |
+----------------------+-------------------+---------+-------------------+
| ``stuck``,           | No progress for N | problem | Its background    |
| background (BUG_094) | min               |         | work has shown no |
|                      |                   |         | sign of progress  |
|                      |                   |         | for N min.        |
+----------------------+-------------------+---------+-------------------+
| ``error``, degraded  | A hook failed     | problem | One of            |
|                      |                   |         | invariant's hooks |
|                      |                   |         | failed in this    |
|                      |                   |         | session.          |
+----------------------+-------------------+---------+-------------------+
| ``error``, scan      | Cannot read this  | problem | invariant cannot  |
|                      | project           |         | read this         |
|                      |                   |         | project's         |
|                      |                   |         | settings.         |
+----------------------+-------------------+---------+-------------------+
| the oracle older     | Restarting        | problem | invariant was     |
| than the install,    |                   |         | updated on the    |
| ``changed``          |                   |         | Mac after the     |
| (BUG_089)            |                   |         | oracle started.   |
|                      |                   |         | The oracle        |
|                      |                   |         | restarts itself   |
|                      |                   |         | to catch up,      |
|                      |                   |         | within a minute.  |
|                      |                   |         | Then: Until then  |
|                      |                   |         | it cannot read N  |
|                      |                   |         | projects:         |
|                      |                   |         | ``<names>``. (1   |
|                      |                   |         | project)          |
+----------------------+-------------------+---------+-------------------+
| the oracle older     | Restart needed    | problem | The oracle on the |
| than the install,    |                   |         | Mac is older than |
| ``rules`` only       |                   |         | the invariant     |
|                      |                   |         | installed there.  |
|                      |                   |         | Restarting it     |
|                      |                   |         | fixes this;       |
|                      |                   |         | Technical details |
|                      |                   |         | has the command.  |
|                      |                   |         | Then the same     |
|                      |                   |         | "Until then"      |
|                      |                   |         | sentence          |
+----------------------+-------------------+---------+-------------------+
| ``host_gone``        | Paused            | idle    | Its Claude window |
|                      |                   |         | closed without    |
|                      |                   |         | saying so, N ago, |
|                      |                   |         | so nothing is     |
|                      |                   |         | happening until   |
|                      |                   |         | you resume it.    |
+----------------------+-------------------+---------+-------------------+
| ``stranded``         | Its folder is     | problem | The session's     |
|                      | gone              |         | folder no longer  |
|                      |                   |         | exists.           |
+----------------------+-------------------+---------+-------------------+
| ``turn_state``       | Claude is working | working | Claude is working |
| ``busy``             |                   |         | on it; active N   |
|                      |                   |         | min ago.          |
+----------------------+-------------------+---------+-------------------+
| ``turn_state``       | Waiting on N      | working | Claude finished   |
| ``background``       | agent(s), Waiting |         | its turn and is   |
| (BUG_094)            | on N background   |         | waiting on its    |
|                      | command(s), or    |         | background work;  |
|                      | both joined by    |         | active N min ago. |
|                      | "and" ("Waiting   |         |                   |
|                      | on 1 agent and 2  |         |                   |
|                      | background        |         |                   |
|                      | commands");       |         |                   |
|                      | Waiting on        |         |                   |
|                      | background work   |         |                   |
|                      | when the row      |         |                   |
|                      | carries no count  |         |                   |
+----------------------+-------------------+---------+-------------------+
| ``your_turn``        | Waiting for your  | idle    | Claude finished   |
|                      | next message      |         | its turn and is   |
|                      |                   |         | waiting for you.  |
+----------------------+-------------------+---------+-------------------+
| ``parked``           | Paused            | idle    | No Claude window  |
|                      |                   |         | is working on it. |
|                      |                   |         | Resume it to go   |
|                      |                   |         | on.               |
+----------------------+-------------------+---------+-------------------+
| ``teardown_pending`` | Merged, ready to  | idle    | It is merged. Its |
|                      | clean up          |         | folder and branch |
|                      |                   |         | can be removed.   |
+----------------------+-------------------+---------+-------------------+
| ``inherited_env``    | Terminal.app      | idle    | This Claude       |
| (IDEA_035)           | needs a restart   |         | inherited         |
|                      |                   |         | settings from its |
|                      |                   |         | Terminal.app that |
|                      |                   |         | are meant for a   |
|                      |                   |         | Claude window's   |
|                      |                   |         | own tools, so it  |
|                      |                   |         | may draw white    |
|                      |                   |         | blocks and keep   |
|                      |                   |         | no transcript.    |
|                      |                   |         | Quit Terminal.app |
|                      |                   |         | fully and         |
|                      |                   |         | relaunch it from  |
|                      |                   |         | the Dock.         |
+----------------------+-------------------+---------+-------------------+
| unknown              | (none)            | —       | (none)            |
+----------------------+-------------------+---------+-------------------+

**As built with ADR-029 increment 5** (:need:`DEC_ADR_029_D45`). "This panel
never answers prompts." is gone from every waiting sentence: the panel answers
a question and replies to a window waiting for input. **As built with
increment 6** (:need:`DEC_ADR_029_D55`) the permission sentence is "Answer
it here or on the Mac." too, since the panel answers permission prompts.

Lanes and phases
~~~~~~~~~~~~~~~~

+----------------+---------+-------------------------------------------+
| Methodology    | Lane    | Phases                                    |
+================+=========+===========================================+
| ``tdd``        | feature | designing: Designing; red: Writing tests; |
|                |         | green: Making tests pass; refactor:       |
|                |         | Tidying up; reviewing: In review          |
+----------------+---------+-------------------------------------------+
| ``bugfix``     | bug fix | triaging: Looking at the bug;             |
|                |         | reproducing: Reproducing the bug;         |
|                |         | reproduced: Bug reproduced;               |
|                |         | not_reproducible: Could not reproduce;    |
|                |         | fixing: Fixing a bug; verifying: Checking |
|                |         | the fix                                   |
+----------------+---------+-------------------------------------------+
| ``chore``      | chore   | doing: Working; reviewing: In review      |
+----------------+---------+-------------------------------------------+
| ``spec-first`` | feature | designing: Designing; specified: Spec     |
|                |         | written; implementing: Building;          |
|                |         | reviewing: In review                      |
+----------------+---------+-------------------------------------------+
| ``docs``       | docs    | drafting: Writing docs; reviewing: In     |
|                |         | review                                    |
+----------------+---------+-------------------------------------------+
| ``docs-``      | docs    | drafting: Writing docs; reviewing: In     |
| ``project``    |         | review                                    |
+----------------+---------+-------------------------------------------+
| ``none``       | (none)  | working: Working                          |
+----------------+---------+-------------------------------------------+
| any other      | (none)  | (none)                                    |
+----------------+---------+-------------------------------------------+

A terminal or abandoned phase is never shown on a live card. A machine a
project defines itself gets no phrase, unless its state name is one of
these (ADR-009 D3).

Steps
~~~~~

+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| Recommended command                                | Card button   | Confirm     | Confirm         | Run button  |
|                                                    |               | title       | sentence        |             |
+====================================================+===============+=============+=================+=============+
| ``pipeline test --id … --selector …`` (the         | Re-run tests… | Re-run the  | Runs the tests  | Run tests   |
| session's last scoped run, BUG_093)                |               | tests?      | this session    |             |
|                                                    |               |             | last ran in     |             |
|                                                    |               |             | ``<project>``,  |             |
|                                                    |               |             | in its own      |             |
|                                                    |               |             | folder and with |             |
|                                                    |               |             | its own         |             |
|                                                    |               |             | settings, and   |             |
|                                                    |               |             | records the     |             |
|                                                    |               |             | result. Nothing |             |
|                                                    |               |             | is changed or   |             |
|                                                    |               |             | deleted.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``pipeline gates --id``                            | Show          | Show what   | Lists the       | Show        |
|                                                    | blockers…     | is blocking | checks this     | blockers    |
|                                                    |               | it?         | session still   |             |
|                                                    |               |             | owes and what   |             |
|                                                    |               |             | clears each.    |             |
|                                                    |               |             | Nothing is      |             |
|                                                    |               |             | changed.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``context --id``                                   | Show its      | Show what   | Prints the      | Show        |
|                                                    | instructions… | the session | session's       |             |
|                                                    |               | is being    | current         |             |
|                                                    |               | told?       | instructions.   |             |
|                                                    |               |             | Nothing is      |             |
|                                                    |               |             | changed.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session review --id``                            | Review…       | Run the     | Runs the review | Run review  |
|                                                    |               | review      | checks and      |             |
|                                                    |               | checks?     | marks the       |             |
|                                                    |               |             | session         |             |
|                                                    |               |             | reviewed if     |             |
|                                                    |               |             | they pass.      |             |
|                                                    |               |             | Nothing is      |             |
|                                                    |               |             | merged.         |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session merge --id``                             | Merge…        | Merge this  | Merges the      | Merge       |
|                                                    |               | session?    | session's       |             |
|                                                    |               |             | branch from the |             |
|                                                    |               |             | main checkout.  |             |
|                                                    |               |             | Its folder and  |             |
|                                                    |               |             | branch stay     |             |
|                                                    |               |             | until clean-up. |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session teardown --id``                          | Clean up…     | Remove the  | Removes the     | Remove      |
|                                                    |               | folder and  | merged          | folder and  |
|                                                    |               | branch?     | session's       | branch      |
|                                                    |               |             | folder and      |             |
|                                                    |               |             | branch.         |             |
|                                                    |               |             | (Destructive    |             |
|                                                    |               |             | sheet: lists    |             |
|                                                    |               |             | the folder and  |             |
|                                                    |               |             | the branch.)    |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session reap --dry-run``                         | Check         | See what    | Lists the       | Show        |
|                                                    | clean-up…     | clean-up    | sessions whose  |             |
|                                                    |               | would       | folder and      |             |
|                                                    |               | abandon?    | branch are both |             |
|                                                    |               |             | gone. Nothing   |             |
|                                                    |               |             | is changed.     |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session resume --id`` (terminal)                 | Resume…       | Resume in a | Opens Terminal  | Open window |
|                                                    |               | new Claude  | on your Mac and |             |
|                                                    |               | window?     | starts Claude   |             |
|                                                    |               |             | in this         |             |
|                                                    |               |             | session's       |             |
|                                                    |               |             | folder. You can |             |
|                                                    |               |             | pick it up from |             |
|                                                    |               |             | Remote Control  |             |
|                                                    |               |             | on your phone.  |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session resume --id --force`` (terminal)         | Resume…       | Take over   | Its last Claude | Open window |
|                                                    |               | in a new    | window closed   |             |
|                                                    |               | Claude      | without saying  |             |
|                                                    |               | window?     | so. Opens       |             |
|                                                    |               |             | Terminal on     |             |
|                                                    |               |             | your Mac and    |             |
|                                                    |               |             | starts Claude   |             |
|                                                    |               |             | there to take   |             |
|                                                    |               |             | over.           |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session adopt <host> --id``                      | Attach…       | Attach this | Binds the open  | Attach      |
|                                                    |               | window to   | Claude window   |             |
|                                                    |               | its         | to the one      |             |
|                                                    |               | session?    | session here    |             |
|                                                    |               |             | that has none.  |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``oracle close-host <host> --pid --start [--tty]`` | Close…        | Close this  | Ends Claude in  | Close       |
|                                                    |               | Claude      | this window,    | window      |
|                                                    |               | window?     | then closes the |             |
|                                                    |               |             | Terminal tab.   |             |
|                                                    |               |             | You can reopen  |             |
|                                                    |               |             | the             |             |
|                                                    |               |             | conversation    |             |
|                                                    |               |             | later with      |             |
|                                                    |               |             | claude          |             |
|                                                    |               |             | --resume.       |             |
|                                                    |               |             | (Destructive    |             |
|                                                    |               |             | sheet: "This    |             |
|                                                    |               |             | ends" lists the |             |
|                                                    |               |             | window and its  |             |
|                                                    |               |             | process.)       |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``doctor``                                         | Check setup…  | Run         | Checks this     | Run check   |
|                                                    |               | invariant's | project's hooks |             |
|                                                    |               | setup       | and settings.   |             |
|                                                    |               | check?      | Nothing is      |             |
|                                                    |               |             | changed.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| a start (``oracle start-session``, IDEA_030)       | New session…  | Start a new | A new Terminal  | Start       |
|                                                    |               | session?    | window on the   | session     |
|                                                    |               |             | Mac runs Claude |             |
|                                                    |               |             | with Remote     |             |
|                                                    |               |             | Control in      |             |
|                                                    |               |             | ``<project>``'s |             |
|                                                    |               |             | main folder.    |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``info`` step, or waiting                          | (no button)   | —           | —               | —           |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| failing tests with nothing to replay (``info``,    | (no button;   | —           | —               | —           |
| ``reason`` ``rerun_unscoped`` or                   | the detail's  |             |                 |             |
| ``rerun_unrecorded``, BUG_093)                     | "What is      |             |                 |             |
|                                                    | going on"     |             |                 |             |
|                                                    | says why)     |             |                 |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+

Increment 6 added close host. Increment 7 adds rows here for kill a leaked
process, abandon a session, remove an orphaned worktree, and nudge or
re-dispatch a stuck agent, each with its "This deletes" lines.

The chain's actions (ADR-027 increment 3, ``panel._CHAIN_STEPS``). A title
or sentence names the entry, its ref, the neighbour a move passes and the
project:

+-------------------+---------------+------------------+-----------------------------+--------------+
| Command           | Button        | Confirm title    | Confirm sentence            | Run button   |
+===================+===============+==================+=============================+==============+
| ``queue move Qn   | (up chevron,  | Move Q5 up?      | Puts Q5, <ref>, before Q4,  | Move up      |
| --to N            | "Move Q5      |                  | <ref>, in <project>'s       |              |
| --if-queued-at    | up…")         |                  | queue. Nothing starts and   |              |
| P``, N before P   |               |                  | nothing else moves.         |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| the same, N after | (down         | Move Q5 down?    | Puts Q5, <ref>, after Q6,   | Move down    |
| P                 | chevron)      |                  | <ref>, …                    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``queue remove Qn | Remove…       | Take Q5 off the  | Removes Q5, <ref>, from     | Remove from  |
| --if-queued-at    |               | queue?           | <project>'s queue, so the   | queue        |
| P``               |               |                  | chain never starts it. The  |              |
|                   |               |                  | work item itself is not     |              |
|                   |               |                  | touched; queue it again to  |              |
|                   |               |                  | bring it back.              |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Start…        | Start Q5 now?    | A new Terminal window on    | Start        |
| start <key>       |               | (or the item's   | the Mac runs Claude with    | session      |
| --entry Qn`` or   |               | id)              | Remote Control in           |              |
| ``--item <id>``   |               |                  | <project>'s main folder, on |              |
|                   |               |                  | <ref or title>. The chain   |              |
|                   |               |                  | follows it as its next      |              |
|                   |               |                  | session.                    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Pause chain…  | Pause the chain  | Nothing more starts on its  | Pause chain  |
| pause <key>``     |               | in <project>?    | own in <project> until you  |              |
|                   |               |                  | resume it. A session        |              |
|                   |               |                  | already running goes on.    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Resume chain… | Resume the chain | The chain starts queued     | Resume chain |
| resume <key>``    |               | in <project>?    | work in <project> again.    |              |
|                   |               |                  | Nothing that failed is      |              |
|                   |               |                  | retried.                    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Go ahead…     | Let the chain go | The plan's weekly usage     | Go ahead     |
| greenlight``      |               | ahead?           | cannot be read, so nothing  |              |
|                   |               |                  | starts on its own. Go ahead |              |
|                   |               |                  | lets every project's chain  |              |
|                   |               |                  | start queued work until a   |              |
|                   |               |                  | fresh reading arrives,      |              |
|                   |               |                  | which judges again.         |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Continue…     | Type continue    | Types one more "continue"   | Type         |
| continue <key>``  |               | again?           | into the Claude window      | continue     |
|                   |               |                  | working on <ref> and        |              |
|                   |               |                  | watches it again from now.  |              |
|                   |               |                  | Nothing is closed.          |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Retry…        | Close the window | Ends Claude in the stalled  | Close and    |
| retry <key>``     |               | and start Q5     | window and closes its       | retry        |
|                   |               | afresh?          | Terminal tab, then puts Q5, |              |
|                   |               |                  | <ref>, back at the head of  |              |
|                   |               |                  | <project>'s queue to start  |              |
|                   |               |                  | in a new window. The        |              |
|                   |               |                  | session stays parked for    |              |
|                   |               |                  | you to land or abandon.     |              |
|                   |               |                  | (Destructive sheet: "This   |              |
|                   |               |                  | ends" names the window and  |              |
|                   |               |                  | its process.)               |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Close…        | Close the        | Ends Claude in the window   | Close and    |
| close <key>``     |               | stalled window?  | working on <ref> and closes | mark failed  |
|                   |               |                  | its Terminal tab, then      |              |
|                   |               |                  | marks Q5 failed, closed by  |              |
|                   |               |                  | you. Nothing is retried;    |              |
|                   |               |                  | the chain goes on to the    |              |
|                   |               |                  | next queued work. The       |              |
|                   |               |                  | session stays parked for    |              |
|                   |               |                  | you to land or abandon.     |              |
|                   |               |                  | (Destructive sheet.)        |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Close…        | Close Q5's       | Ends Claude in the window   | Close window |
| close-window      |               | window?          | where <ref> landed and      |              |
| <key>``           |               |                  | closes its Terminal tab.    |              |
| (ruling 21)       |               |                  | Its work is merged; the     |              |
|                   |               |                  | chain in <project> goes on  |              |
|                   |               |                  | to the next queued work.    |              |
|                   |               |                  | (Destructive sheet: "This   |              |
|                   |               |                  | ends" names the window and  |              |
|                   |               |                  | its process.)               |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Leave open…   | Leave Q5's       | Keeps the window where      | Leave open   |
| leave-open        |               | window open?     | <ref> landed open. The      |              |
| <key>``           |               |                  | oracle does not ask it      |              |
| (ruling 21)       |               |                  | again. The chain goes on    |              |
|                   |               |                  | beside it. (ADR-031 D13)    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+

Fixed strings
~~~~~~~~~~~~~

+----------------------------------+-----------------------------------+
| Where                            | Text                              |
+==================================+===================================+
| Overview title                   | Sessions                          |
+----------------------------------+-----------------------------------+
| Freshness, fresh / stale         | Live · updated N s ago / Stale ·  |
|                                  | updated N s ago                   |
+----------------------------------+-----------------------------------+
| Leftovers card                   | N leftovers to tidy; "N Claude    |
|                                  | windows with no session, N        |
|                                  | left-over folders"                |
+----------------------------------+-----------------------------------+
| Waiting note                     | A question: its first line, or    |
|                                  | "Can't read this prompt here —    |
|                                  | use the Mac."; input: Claude is   |
|                                  | waiting for your next message.; a |
|                                  | permission prompt, or a question  |
|                                  | not read: Answer it in Claude on  |
|                                  | your Mac or phone. (ADR-029       |
|                                  | increment 5)                      |
+----------------------------------+-----------------------------------+
| Detail sections                  | What is going on · Suggested next |
|                                  | step · More actions · Recent ·    |
|                                  | Technical details                 |
+----------------------------------+-----------------------------------+
| Confirm                          | Command · Copy · Exact folder and |
|                                  | environment · Runs as you on the  |
|                                  | Mac, without the marks of any     |
|                                  | Claude window. · Cancel · This    |
|                                  | confirm expires in M:SS · This    |
|                                  | confirm expired. Look again       |
+----------------------------------+-----------------------------------+
| A masked variable (BUG_093)      | After its ``NAME=value``: "       |
|                                  | (masked; the session's recorded   |
|                                  | value is used when it runs)".     |
|                                  | Copy and the Command line: "# Not |
|                                  | runnable as shown, ``<names>``    |
|                                  | masked: " before the line         |
+----------------------------------+-----------------------------------+
| No re-run offered (BUG_093)      | no scoped run: The phone does not |
|                                  | re-run these tests: no scoped     |
|                                  | test run is on record for this    |
|                                  | session, and the panel never runs |
|                                  | a whole test suite. Run its tests |
|                                  | from the session's own window. ·  |
|                                  | a run older than the record: The  |
|                                  | phone does not re-run these tests |
|                                  | yet: the last scoped run was      |
|                                  | recorded before invariant kept    |
|                                  | the settings it found, so it      |
|                                  | cannot be repeated the same way.  |
|                                  | Run its tests once from the       |
|                                  | session's own window.             |
+----------------------------------+-----------------------------------+
| Destructive confirm              | This deletes · Checked just now · |
|                                  | No Claude window is using this    |
|                                  | session · Checked again the       |
|                                  | moment you press ``<deed>`` ·     |
|                                  | Exact command · This cannot be    |
|                                  | undone.                           |
+----------------------------------+-----------------------------------+
| Close host confirm (inc 6)       | This ends · Claude in             |
|                                  | ``<project>`` · window <first 8>  |
|                                  | · Process ``<pid>`` · idle        |
|                                  | ``<age>`` · Checked just now · No |
|                                  | invariant session is using this   |
|                                  | Claude window · Checked again the |
|                                  | moment you press Close window     |
+----------------------------------+-----------------------------------+
| Result                           | Why · What happened · Show full   |
|                                  | output · Done · stopped after N s |
|                                  | · Done in N s                     |
+----------------------------------+-----------------------------------+
| Failure fallback                 | Failed, exit N.                   |
|                                  | ``<last meaningful line>``        |
+----------------------------------+-----------------------------------+
| Leftovers                        | Things that outlived their        |
|                                  | session. None of them needs you;  |
|                                  | tidy them when you like. · Claude |
|                                  | windows with no session ·         |
|                                  | Left-over folders · Show N more · |
|                                  | Close… · Remove…                  |
+----------------------------------+-----------------------------------+
| Not closeable (BUG_099)          | ``<state>`` · window <first 8> ·  |
|                                  | cannot close from here:           |
|                                  | ``<why>``, the why as in "A       |
|                                  | window that fails a close guard"  |
+----------------------------------+-----------------------------------+
| Leftover classes (inc 6)         | leftover host: Still open on the  |
|                                  | Mac · unmanaged: Open, never had  |
|                                  | a session · recently active       |
|                                  | (leftover or unmanaged): Active,  |
|                                  | no session · gone: Already closed |
|                                  | · record only · unknown: Process  |
|                                  | id not recorded (no pid), Still   |
|                                  | open on the Mac (alive, no        |
|                                  | activity known) · process ids     |
|                                  | disagree: Its process ids         |
|                                  | disagree                          |
+----------------------------------+-----------------------------------+
| New session (IDEA_030)           | New session… · Projects · Project |
|                                  | · Name · Remote Control name:     |
|                                  | ``<name>`` · First message        |
|                                  | (optional) · Claude starts with   |
|                                  | this message. Leave it empty to   |
|                                  | start without one. · Exact        |
|                                  | command and folder · Start        |
|                                  | session · N Claude windows        |
|                                  | already open here / 1 Claude      |
|                                  | window already open here / No     |
|                                  | Claude window is open here · Main |
|                                  | folder has uncommitted changes (N |
|                                  | files) / (1 file) / Main folder   |
|                                  | has no uncommitted changes /      |
|                                  | Could not tell whether the main   |
|                                  | folder has uncommitted changes ·  |
|                                  | No open session / 1 open session  |
|                                  | / N open sessions, with " · N     |
|                                  | paused" appended when nonzero     |
+----------------------------------+-----------------------------------+
| Starting card (IDEA_030)         | Starting… · Did not start · The   |
|                                  | window did not appear on the Mac  |
|                                  | within a minute; check the Mac (a |
|                                  | trust prompt or a login may be    |
|                                  | waiting). · Claude is running in  |
|                                  | a new window on the Mac. Pick it  |
|                                  | up from Remote Control on your    |
|                                  | phone as ``<name>``.              |
+----------------------------------+-----------------------------------+
| Chain line (ADR-027 inc 3)       | Chain: running ``<entry>`` /      |
|                                  | starting ``<entry>`` / paused /   |
|                                  | held / waiting / idle / cannot be |
|                                  | read, then · N queued and · N     |
|                                  | proposed when nonzero             |
+----------------------------------+-----------------------------------+
| Chain screen (ADR-027 inc 3)     | Chain · Now · Proposed · Queue ·  |
|                                  | Running ``<entry>`` / Starting    |
|                                  | ``<entry>`` / Paused / Held /     |
|                                  | Waiting / Idle / Cannot be read · |
|                                  | Nothing is queued. · ``<entry>``  |
|                                  | · ``<ref>`` · Offered, never      |
|                                  | started on its own · Triage of    |
|                                  | ``<entry>`` · Retry of            |
|                                  | ``<entry>`` · Added by you /      |
|                                  | Added by the oracle / Added by a  |
|                                  | session / Added from the backlog  |
|                                  | (inc 5) · Serves ``<item>`` ·     |
|                                  | Reproduction saw nothing (N of 2  |
|                                  | runs) · Move ``<entry>`` up… /    |
|                                  | Move ``<entry>`` down… (the icon  |
|                                  | buttons' labels) · From the       |
|                                  | queue: it starts only when you    |
|                                  | start it. · The backlog's first   |
|                                  | ready item, offered because       |
|                                  | nothing is queued. · Running in a |
|                                  | window on the Mac · Reproducing   |
|                                  | in a window on the Mac (inc 5) ·  |
|                                  | Opening its                       |
|                                  | window on the Mac · Stalled at a  |
|                                  | usage limit / Stalled on an error |
|                                  | / Stalled, then · nudged N ago /  |
|                                  | · nudged just now / · still       |
|                                  | stalled after one nudge / ·       |
|                                  | nudged once it resets / · not     |
|                                  | nudged                            |
+----------------------------------+-----------------------------------+
| Chain screen's What is going on  | The chain started ``<entry>``,    |
|                                  | ``<ref>``, and follows it until   |
|                                  | its session ends. · The chain is  |
|                                  | opening a window on the Mac for   |
|                                  | ``<entry>``, ``<ref>``. · The     |
|                                  | chain is paused. ``<who>``        |
|                                  | Nothing starts on its own until   |
|                                  | you resume it. · The plan's       |
|                                  | weekly usage holds the chain, so  |
|                                  | queued work waits. ``<the hold>`` |
|                                  | · 1 entry is queued. It starts    |
|                                  | when nothing else runs in         |
|                                  | ``<project>``. / N entries are    |
|                                  | queued. The next one starts when  |
|                                  | nothing else runs in              |
|                                  | ``<project>``. · Nothing is       |
|                                  | queued in ``<project>``. ·        |
|                                  | invariant cannot read this        |
|                                  | project's chain now. Who paused   |
|                                  | it: It was paused by hand. / A    |
|                                  | session reported that it is       |
|                                  | blocked or needs you. / A triage  |
|                                  | failed, so nobody is left to      |
|                                  | judge the failure. / It was       |
|                                  | paused for a reason Technical     |
|                                  | details names.                    |
+----------------------------------+-----------------------------------+
| Chain cards (ADR-027 inc 3)      | Proposed · Still stalled · Not    |
|                                  | nudged · One nudge did not move   |
|                                  | it. Continue types once more;     |
|                                  | Retry and Close end its window. · |
|                                  | It could not be nudged: its       |
|                                  | Terminal tab was not found.       |
|                                  | Continue, Retry or Close. · It    |
|                                  | could not be nudged: typing into  |
|                                  | its tab failed. Continue, Retry   |
|                                  | or Close. · The chain is paused · |
|                                  | Chain paused · Every project ·    |
|                                  | The weekly usage cannot be read · |
|                                  | The weekly usage is over the cap  |
|                                  | · Held · No reading yet: the      |
|                                  | status line that records it is    |
|                                  | not installed. / The last reading |
|                                  | has no weekly figure. / The last  |
|                                  | reading is N old., then Nothing   |
|                                  | starts on its own until a fresh   |
|                                  | reading arrives; Go ahead lets    |
|                                  | the chain start queued work until |
|                                  | then. · N% of the week is used,   |
|                                  | at or over the cap of N%. Nothing |
|                                  | starts on its own until it falls; |
|                                  | a start by hand still runs.       |
+----------------------------------+-----------------------------------+
| Chain's destructive sheet        | This ends · Claude in             |
|                                  | ``<project>`` · window <first 8>  |
|                                  | · Process ``<pid>`` · idle        |
|                                  | ``<age>`` / Its window has        |
|                                  | already closed; nothing is ended  |
|                                  | · Checked just now · It is still  |
|                                  | the chain's current start, and    |
|                                  | still stalled · Checked again the |
|                                  | moment you press ``<deed>`` · On  |
|                                  | the Mac, for every project (the   |
|                                  | greenlight's place)               |
+----------------------------------+-----------------------------------+
| Chain's Technical details        | Chain start ``<id>`` · state      |
|                                  | ``<state>`` · session ``<id>`` ·  |
|                                  | window ``<name>`` · Paused by     |
|                                  | ``<by>`` since ``<when>``:        |
|                                  | ``<reason>`` · ``<entry>``        |
|                                  | ``<ref>`` · done / failed:        |
|                                  | ``<reason>`` · Queue error:       |
|                                  | ``<error>`` · Ledger error:       |
|                                  | ``<error>``; the usage card's:    |
|                                  | Weekly usage N% · five-hour N% ·  |
|                                  | cap N% · Read at ``<when>`` / No  |
|                                  | reading recorded · Go ahead given |
|                                  | ``<when>``                        |
+----------------------------------+-----------------------------------+
| Notifications (ADR-027 inc 4)    | Notifications · Alerts on this    |
|                                  | device · Turn on · Turn off ·     |
|                                  | Asking this device… · On: the     |
|                                  | Mac's alerts and the chain's      |
|                                  | notices reach this device. · On,  |
|                                  | but the last one did not arrive:  |
|                                  | ``<why>``. · Off. Turn them on to |
|                                  | get the Mac's alerts and the      |
|                                  | chain's notices here as well. ·   |
|                                  | The Mac cannot send them:         |
|                                  | invariant's oracle extra is not   |
|                                  | installed there. · They need the  |
|                                  | page over HTTPS, which the Mac is |
|                                  | not serving yet. · The Mac cannot |
|                                  | read where it keeps them. · Add   |
|                                  | this page to your Home Screen,    |
|                                  | then turn them on from there. ·   |
|                                  | This browser cannot receive them. |
|                                  | · This browser blocks them for    |
|                                  | this page; allow them in its      |
|                                  | settings. · That did not work:    |
|                                  | ``<error>``                       |
+----------------------------------+-----------------------------------+
| Back                             | Sessions                          |
+----------------------------------+-----------------------------------+
| Technical details                | Session ``<id>`` · state          |
|                                  | ``<state>`` · lane                |
|                                  | ``<methodology>``:``<phase>``;    |
|                                  | Host ``<id>`` · process id        |
|                                  | ``<pid>`` / process id not        |
|                                  | recorded / process ids disagree:  |
|                                  | ``<source>`` ``<pid>`` (<alive,   |
|                                  | gone or unknown>), …; in a store  |
|                                  | project (ADR-014 D5, increment    |
|                                  | 4b): Docs lock · holds ``<unit>`` |
|                                  | · <age> · queue ``<ids>`` ·       |
|                                  | stale: <why>; Docs lock · queued  |
|                                  | for ``<unit>`` at position N      |
|                                  | behind ``<id>``                   |
+----------------------------------+-----------------------------------+
| The oracle out of date (BUG_089) | Card: kicker Session Oracle · The |
|                                  | oracle is out of date · Not read: |
|                                  | ``<names>``. Technical details:   |
|                                  | Started from ``<digest>``,        |
|                                  | installed ``<digest>`` · Rules    |
|                                  | this build lacks: ``<ids>`` ·     |
|                                  | ``<project>``: ``<load error>`` · |
|                                  | Restart by hand: invariant oracle |
|                                  | install, and invariant oracle     |
|                                  | install --web for this page       |
+----------------------------------+-----------------------------------+

Times
~~~~~

Ages are relative and short: "now" under a minute, "N min" under an hour,
"N h" under two days, then "N days". "Active N min ago" on a compact card.
"Recent" shows the local clock time for today, and the date otherwise. An
age is shown only when the fact has a recorded time (BUG_078 makes the last
activity true).

Behaviour rules
---------------

- **Order.** Groups as above. Within a group: severity (high, medium, low,
  info), then the oldest condition first. Ties keep the document's order.
- **No mid-word breaks.** ``overflow-wrap: normal; word-break: normal``
  everywhere. Paths and commands are single-line scrollers, or carry a
  ``<wbr>`` after ``/``, ``-``, ``_`` and ``.`` where they wrap (ADR-009 D12).
- **The first view fits.** At 390 px wide, the strip and the Needs you cards
  need no horizontal scrolling.
- **Refresh.** Unchanged (ADR-008 D6, D18): the timer at the snapshot's
  interval, the backoff, the freshness line and the stale flag. An open
  sheet, an open disclosure and the scroll position survive a refresh.
- **Copy.** ``navigator.clipboard.writeText`` over HTTPS. Over plain HTTP the
  button selects the command's text instead (ADR-009 D5).
- **Expiry.** The sheet counts down from the confirm's ``expires_in``.
- **Waiting rows** never get a step's button (ADR-009 D8). A row waiting
  for input gets "Reply…" and one waiting on a question the page read gets
  "Answer…", which open the conversation and run no step (ADR-029 D10,
  increments 3 and 5); a permission prompt's is increment 6's.
- **Safe areas** on every screen and sheet (ADR-009 D10).

Where the build departs from the mockup
---------------------------------------

The mockup's content is illustrative. The build follows this page where they
differ:

+-----------------------------------------------+------------------------------------------------------------+------------------------+
| Mockup                                        | Build                                                      | Why                    |
+===============================================+============================================================+========================+
| "Close…" and "Remove…" pills 36 px, sheet     | visible size kept, hit area 44 px                          | ADR-009 D12            |
| Copy 32 px                                    |                                                            |                        |
+-----------------------------------------------+------------------------------------------------------------+------------------------+
| Result "Why": "Heap could not choose a        | a cause only when invariant wrote it, else "Failed, exit   | The mockup's sentence  |
| simulator: 4 are running…"                    | N" and the last meaningful line                            | names a cause the      |
|                                               |                                                            | output does not state  |
|                                               |                                                            | (ADR-009 D9)           |
+-----------------------------------------------+------------------------------------------------------------+------------------------+
| Destructive command                           | no ``--force``; run from the main checkout                 | ``--force`` overrides  |
| ``invariant session teardown --id … --force`` |                                                            | a refusal the oracle   |
|                                               |                                                            | must keep (ADR-009 D7) |
+-----------------------------------------------+------------------------------------------------------------+------------------------+
| "Abandon session"                             | a pinned                                                   | ``session transition`` |
|                                               | ``invariant session transition abandoned --id <session>``, | took no ``--id`` when  |
|                                               | or a new subcommand, decided in increment 7                | this was written; it   |
|                                               |                                                            | takes one now, as      |
|                                               |                                                            | every                  |
|                                               |                                                            | session-resolving      |
|                                               |                                                            | command does           |
|                                               |                                                            | (IDEA_042)             |
+-----------------------------------------------+------------------------------------------------------------+------------------------+
| A "Forget" button on a gone host              | no button; gone rows age out after 24 h                    | IDEA_025 puts any      |
|                                               |                                                            | action on a gone row   |
|                                               |                                                            | out of scope.          |
|                                               |                                                            | Forgetting a record is |
|                                               |                                                            | an open question       |
+-----------------------------------------------+------------------------------------------------------------+------------------------+
| No Idle group drawn                           | an Idle group after Working, compact cards, no tile        | The user's order is    |
|                                               |                                                            | needs you, problems,   |
|                                               |                                                            | working, idle          |
+-----------------------------------------------+------------------------------------------------------------+------------------------+
| No success sheet drawn                        | the result sheet with a tick                               | Derived from screen 5  |
+-----------------------------------------------+------------------------------------------------------------+------------------------+

As built in increment 3
-----------------------

Where the build had to decide something this page left open. Each is in
``oracle/panel``'s table, the only place the strings are spelled.

+----------------------------------+----------------------------------+
| Question                         | As built                         |
+==================================+==================================+
| The title of a row that is not a | "A Claude window with no         |
| session (an alerting orphan      | session", "A record invariant    |
| host, an unreadable record)      | cannot read"; a session with     |
|                                  | neither a name nor a task is     |
|                                  | "Unnamed session". The name      |
|                                  | drops its trailing id, and       |
|                                  | dashes become spaces             |
+----------------------------------+----------------------------------+
| "Paused" for a window that       | "Its Claude window closed        |
| closed without saying so         | without saying so, so nothing is |
|                                  | happening until you resume it."  |
|                                  | The "N ago" form waits for a     |
|                                  | true time: the only one today is |
|                                  | the attention record's           |
|                                  | modification time, which BUG_078 |
|                                  | shows is not one                 |
+----------------------------------+----------------------------------+
| A sentence whose time or count   | Its short form: "Claude asked    |
| is unknown                       | for permission.", "The last test |
|                                  | run failed.", "A check refused   |
|                                  | the last step." (the rules it    |
|                                  | knows are named, in plain words, |
|                                  | from a short table of the common |
|                                  | gates; an unknown rule is never  |
|                                  | named)                           |
+----------------------------------+----------------------------------+
| "Its Claude window closed" on a  | the note for a ``parked`` or     |
| card                             | ``host_gone`` row, followed by   |
|                                  | the phase ("Its Claude window    |
|                                  | closed. Fixing a bug.")          |
+----------------------------------+----------------------------------+
| A compact card with no phase or  | "Active N min ago" alone,        |
| no activity                      | "Active now" under a minute, or  |
|                                  | nothing                          |
+----------------------------------+----------------------------------+
| Leftover rows before increment 6 | A Claude window: "``<project>``  |
|                                  | · idle N" over "Still open on    |
|                                  | the Mac", "Already closed ·      |
|                                  | record only" or "Process id not  |
|                                  | recorded", then "· window <first |
|                                  | 8 of its id>". A folder:         |
|                                  | "``<project>`` ·                 |
|                                  | ``<folder name>``" over "On      |
|                                  | branch ``<branch>``" or "Not on  |
|                                  | a branch". The card's breakdown  |
|                                  | is singular for one ("1 Claude   |
|                                  | window with no session")         |
+----------------------------------+----------------------------------+
| The never-read freshness line    | "Stale · not updated yet"        |
+----------------------------------+----------------------------------+
| A failed refresh                 | a red line under the header,     |
|                                  | "Refresh failed N times in a row |
|                                  | (``<reason>``). Retrying."       |
+----------------------------------+----------------------------------+
| The result before increment 5    | "Running…", "Done in N s",       |
|                                  | "Failed, exit N" (or "Failed"    |
|                                  | for a window that did not open), |
|                                  | "Opened in a new window", the    |
|                                  | deed and "stopped after N s"     |
|                                  | under it, the output behind      |
|                                  | "Show full output". No "Why"     |
|                                  | yet: that is the summariser of   |
|                                  | increment 5                      |
+----------------------------------+----------------------------------+
| "Recent" entries                 | "Claude asked for permission",   |
|                                  | "Claude asked you a question",   |
|                                  | "A check refused the last step", |
|                                  | "A hook failed", "Claude started |
|                                  | working", "Claude finished its   |
|                                  | turn", "Its plan was updated",   |
|                                  | and "``<deed>``: ``<result>``"   |
|                                  | for this device's actions        |
+----------------------------------+----------------------------------+
| More actions                     | Not drawn in increment 3. The    |
|                                  | server derives only a row's      |
|                                  | recommended step (ADR-008 D9),   |
|                                  | so a second action such as       |
|                                  | resume, when it is not the       |
|                                  | suggestion, needs a route of its |
|                                  | own; increment 7 adds the        |
|                                  | section with its rows            |
+----------------------------------+----------------------------------+
| The destructive sheet for "Clean | ``session teardown`` is the one  |
| up…"                             | destructive step that exists     |
|                                  | today. Its sheet lists the       |
|                                  | folder and the branch, ends its  |
|                                  | sentence with "This cannot be    |
|                                  | undone.", puts Cancel first and  |
|                                  | the command behind "Exact        |
|                                  | command". "Checked just now"     |
|                                  | waits for increment 7's          |
|                                  | re-check, so it is not shown     |
+----------------------------------+----------------------------------+
| Freshness on the detail and      | The freshness line stays above   |
| leftovers screens                | the back link on every screen,   |
|                                  | so a stale read is never out of  |
|                                  | sight. The title and Refresh     |
|                                  | show on the overview only        |
+----------------------------------+----------------------------------+
| Copy feedback                    | the sheet's Copy reads "Copied"; |
|                                  | the detail's icon button's label |
|                                  | becomes "Copied"                 |
+----------------------------------+----------------------------------+

As built in increment 4
-----------------------

The home-screen app (ADR-009 D10). Where the build decided what this page
left open:

+------------------------+---------------------------------------------+
| Question               | As built                                    |
+========================+=============================================+
| The app's name         | "Session Oracle", short name and            |
|                        | home-screen title "Oracle", both in         |
|                        | ``panel.WORDS`` (``app_name``,              |
|                        | ``app_short_name``)                         |
+------------------------+---------------------------------------------+
| The manifest           | ``/manifest.webmanifest``:                  |
|                        | ``display: standalone``, ``id``,            |
|                        | ``start_url`` and ``scope`` ``/``,          |
|                        | ``background_color`` and ``theme_color``    |
|                        | the ``bg`` token (``#0B0C0E``), and the     |
|                        | 192- and 512-pixel icons. Linked from the   |
|                        | panel only, with                            |
|                        | ``crossorigin="use-credentials"``           |
+------------------------+---------------------------------------------+
| The icon               | The summary strip's four accents            |
|                        | (``accent-needs``, ``accent-problem``,      |
|                        | ``accent-working``, ``accent-idle``) as a   |
|                        | two-by-two grid of rounded tiles on the     |
|                        | ``bg`` ground, all of it inside the central |
|                        | circle of radius 0.4 a maskable icon keeps. |
|                        | Drawn by ``webpage.icon`` as an 8-bit RGB   |
|                        | PNG with ``zlib``, edges smoothed from the  |
|                        | tiles' signed distance; deterministic, no   |
|                        | file, no dependency. Sizes 180              |
|                        | (``apple-touch-icon``), 192 and 512, each   |
|                        | at its own path                             |
+------------------------+---------------------------------------------+
| The iOS tags           | ``apple-mobile-web-app-capable``, status    |
|                        | bar ``black-translucent`` (the page draws   |
|                        | under it and pads by the top inset),        |
|                        | ``apple-mobile-web-app-title``, and         |
|                        | ``theme-color`` the ``bg`` token. On the    |
|                        | panel only; the "not paired", pairing and   |
|                        | message pages carry none of the app's head  |
+------------------------+---------------------------------------------+
| Safe areas             | ``viewport-fit=cover`` on every page, so    |
|                        | ``env(safe-area-inset-*)`` is not zero; the |
|                        | body pads by all four insets plus its       |
|                        | margins, and the bottom sheet pads by the   |
|                        | bottom inset plus 34 px and by the side     |
|                        | insets plus 16 px                           |
+------------------------+---------------------------------------------+
| The token              | Unchanged (ADR-008 D4): the manifest and    |
|                        | icon routes answer a paired device and      |
|                        | nobody else, and read nothing from the      |
|                        | machine                                     |
+------------------------+---------------------------------------------+
| Pairing inside the app | The "not paired" page links "Enter a        |
|                        | pairing code" to ``/pair``, which is inside |
|                        | the app's scope, so a code from             |
|                        | ``oracle web pair`` can be typed in the     |
|                        | standalone app itself                       |
+------------------------+---------------------------------------------+

The two iOS checks of ADR-009 D10 could not be made on a device in this
increment. The user made both on an iPhone on 2026-10-25: the four-tile icon
appeared on the home screen (iOS sends the cookie for the touch icon), and
the home-screen app opened without asking to pair again (it shares Safari's
pairing). The token rule stands unchanged.

As built in increment 5
-----------------------

Failure reasons (ADR-009 D9). Where the build decided what this page left
open:

+----------------------------------+----------------------------------+
| Question                         | As built                         |
+==================================+==================================+
| Where the reason is made         | ``webactions.evidence`` reads    |
|                                  | the job's kept output (the same  |
|                                  | tail "Show full output" shows)   |
|                                  | for two facts: the last line     |
|                                  | that starts with ``invariant:``  |
|                                  | at the start of a line, which is |
|                                  | the line the CLI writes for an   |
|                                  | error it raised, and the last    |
|                                  | meaningful line.                 |
|                                  | ``panel.why_words`` words them,  |
|                                  | so the sentence's every word is  |
|                                  | in the panel's table.            |
|                                  | ``webactions.summarise`` joins   |
|                                  | the two, once, when the job      |
|                                  | ends; the job keeps it as        |
|                                  | ``words.why``                    |
+----------------------------------+----------------------------------+
| What counts as invariant's own   | Only ``invariant: <message>`` at |
| line                             | the very start of a line, after  |
|                                  | colour codes are removed; an     |
|                                  | indented one, or another prefix  |
|                                  | such as ``myinvariant:``, is the |
|                                  | target's text. The last such     |
|                                  | line wins, and only its first    |
|                                  | line is read, so a multi-line    |
|                                  | message (a discovery's shell     |
|                                  | script) never reaches the        |
|                                  | sentence                         |
+----------------------------------+----------------------------------+
| The causes the table words       | A discovery that produced        |
|                                  | nothing: "invariant could not    |
|                                  | get a value for ``<key>``: its   |
|                                  | discovery found none, or could   |
|                                  | not choose between several."     |
|                                  | (BUG_093: a discovery that       |
|                                  | refuses to guess between         |
|                                  | several, such as several booted  |
|                                  | simulators, produces nothing     |
|                                  | too, and the sentence used to    |
|                                  | hide that.) A discovery that     |
|                                  | timed out: "invariant ran out of |
|                                  | time finding a value for         |
|                                  | ``<key>``." Any other own line   |
|                                  | is quoted, not reworded:         |
|                                  | "invariant said: ``<message>``"  |
+----------------------------------+----------------------------------+
| The fallback                     | "Failed, exit N.                 |
|                                  | ``<last meaningful line>``", or  |
|                                  | "Failed. ``<line>``" when there  |
|                                  | is no exit status (a timeout, a  |
|                                  | command that could not start, a  |
|                                  | window that did not open, a      |
|                                  | runner that raised). Output with |
|                                  | nothing in it reads "… It        |
|                                  | printed nothing."; output that   |
|                                  | is all noise reads "… See the    |
|                                  | full output."                    |
+----------------------------------+----------------------------------+
| The last meaningful line         | Not blank, not a traceback's     |
|                                  | header, frame, source line or    |
|                                  | caret line, not "During handling |
|                                  | of the above exception…", not a  |
|                                  | progress bar (block characters,  |
|                                  | ``[=====>   ]``, a trailing      |
|                                  | ``[ 50%]``, \`45%                |
+----------------------------------+----------------------------------+
| Its length                       | At most 160 characters of the    |
|                                  | quoted line, ending in "…" when  |
|                                  | cut                              |
+----------------------------------+----------------------------------+
| Success, and a running job       | ``words.why`` is empty, and the  |
|                                  | sheet draws no "Why" panel       |
+----------------------------------+----------------------------------+
| The sheet                        | The "Why" panel is an inset      |
|                                  | block under the headline,        |
|                                  | labelled from ``WORDS.why``,     |
|                                  | with the sentence as text; "Show |
|                                  | full output" stays closed under  |
|                                  | it, and the output is unchanged  |
|                                  | (the existing 64 KiB tail)       |
+----------------------------------+----------------------------------+
| The headline                     | Unchanged from increment 3       |
|                                  | ("Failed, exit N", "Failed");    |
|                                  | the mockup's "The tests did not  |
|                                  | start" would name a cause the    |
|                                  | output does not state            |
+----------------------------------+----------------------------------+

As built for BUG_093: the session's own re-run
----------------------------------------------

The phone's "Re-run tests…" re-runs the session's own scoped tests, with the
values its own run found (oracle.md, "``oracle/recommend``"). Where the build
decided what this page left open:

+----------------------------------+--------------------------------------------+
| Question                         | As built                                   |
+==================================+============================================+
| What runs                        | ``invariant pipeline test --id <session>`` |
|                                  | with each selector of the session's newest |
|                                  | scoped run, in its folder, with            |
|                                  | ``INVARIANT_<KEY>`` for each value that    |
|                                  | run's discovery resolved. The session      |
|                                  | rides in the argv, never in the            |
|                                  | environment (IDEA_042), so the Copy line   |
|                                  | starts with ``invariant`` unless a         |
|                                  | discovery value leads it. Never the whole  |
|                                  | suite                                      |
+----------------------------------+--------------------------------------------+
| A value the privacy patterns     | Shown masked everywhere the panel shows    |
| flag                             | it: the confirm's "Exact folder and        |
|                                  | environment", the Command line and Copy,   |
|                                  | and the detail's Copy. The real value      |
|                                  | reaches only the command's own             |
|                                  | environment, when it runs, read from the   |
|                                  | one run that was confirmed                 |
+----------------------------------+--------------------------------------------+
| The Copy line with a masked      | A shell comment, "# Not runnable as shown, |
| value                            | ``<names>`` masked: ``<line>``": pasted,   |
|                                  | it runs nothing, since the line shown is   |
|                                  | not the command that runs                  |
+----------------------------------+--------------------------------------------+
| A value nothing flags            | Shown as before, ``NAME=value``            |
+----------------------------------+--------------------------------------------+
| Nothing to replay                | No button on the card or in the detail;    |
|                                  | the detail's "What is going on" ends with  |
|                                  | the reason, from the "No re-run offered"   |
|                                  | fixed strings                              |
+----------------------------------+--------------------------------------------+
| The step's sentence              | "Runs the tests this session last ran in   |
|                                  | ``<project>``, in its own folder and with  |
|                                  | its own settings, …": "test suite" was no  |
|                                  | longer true                                |
+----------------------------------+--------------------------------------------+
| The audit log                    | Unchanged: the argv and cwd, and no        |
|                                  | environment                                |
+----------------------------------+--------------------------------------------+

As built in increment 6
-----------------------

Orphan classes and close host (IDEA_025 scope v1, ADR-009 D15). Where the
build decided what this page left open:

+----------------------------------+-------------------------------------------------------------------------------+
| Question                         | As built                                                                      |
+==================================+===============================================================================+
| Where the class is made          | ``signals.orphan_class``, the ``orphan_host`` marker's ``cause``: ``gone``    |
|                                  | (its process is gone), ``unknown`` (no pid that can be asked, a conflict, or  |
|                                  | no activity known), ``active`` (alive and heard from within an hour,          |
|                                  | ``Thresholds.orphan_idle_minutes``, or mid-turn by ``signals.turn_state``:    |
|                                  | working, or waiting on the person), ``leftover`` (alive, idle, its session    |
|                                  | ended), ``unmanaged`` (alive, idle, never bound here). None alerts            |
+----------------------------------+-------------------------------------------------------------------------------+
| What mid-turn means (BUG_087)    | ``signals.turn_state``, the one answer the class, the ``waiting``, ``stuck``  |
|                                  | and ``your_turn`` signals, the gate cache and the Working group read. When    |
|                                  | Claude Code's per-process record verified the host (alive), its ``status``    |
|                                  | outranks the attention record: ``busy`` is working, ``idle`` is not mid-turn, |
|                                  | ``waiting`` is waiting on the person. Without it, a permission prompt or a    |
|                                  | question is waiting, an idle prompt ends the turn, and a ``running`` turn     |
|                                  | counts only while the host was heard from within ``orphan_idle_minutes``: a   |
|                                  | missed Stop leaves it ``running`` for ever, and six idle windows read         |
|                                  | "Active, no session" for up to 44 hours. BUG_094 adds ``background``: Claude  |
|                                  | Code's ``shell`` status, or an open entry in the attention record's           |
|                                  | background ledger, after the main turn ended. It is mid-turn, so the class is |
|                                  | ``active``, the gate cache waits, and the row is under Working, never         |
|                                  | ``your_turn`` (oracle.md, "Mid-turn")                                         |
+----------------------------------+-------------------------------------------------------------------------------+
| A window Claude says is waiting  | Never closeable: it is ``active``, and it raises the existing ``waiting``     |
|                                  | alert (cause ``input`` when the hooks recorded no prompt), so it sits in      |
|                                  | Needs you as "Waiting for you" with no button, never on the leftovers screen, |
|                                  | and ``recommend`` offers nothing to run (ADR-009 D8)                          |
+----------------------------------+-------------------------------------------------------------------------------+
| Who is offered Close             | A ``leftover`` or ``unmanaged`` row that is alive, whose pid is the           |
|                                  | per-process record's (``pid_source`` ``record`` or ``both``), or an attention |
|                                  | pid the scan verified with ``ps`` and ``lsof`` (``attention+ps``, BUG_099),   |
|                                  | with a start token and no ``pid_conflict``, whose ``cwd`` (the record's, or   |
|                                  | the one ``lsof`` read) is this project's root, a folder under it or one of    |
|                                  | its worktrees (``rooted_here``), and that no live session in another          |
|                                  | registered project lists (``claimed_elsewhere``, BUG_040). ``recommend``      |
|                                  | makes the close its step; an unmanaged host is offered Attach instead only    |
|                                  | when the match is unique both ways: the project has exactly one session it    |
|                                  | could take, and no other live orphan host here could take that session        |
|                                  | (``adopt_rivals``). Six windows that all list one session are each offered    |
|                                  | Close                                                                         |
+----------------------------------+-------------------------------------------------------------------------------+
| The pill                         | On the leftovers screen, by the row: the step's button ("Close…" or           |
|                                  | "Attach…") when the page may act, 36 px visible and 44 px to tap; it opens    |
|                                  | the confirm sheet over the leftovers screen, and Cancel returns there         |
+----------------------------------+-------------------------------------------------------------------------------+
| The sheet                        | The destructive sheet, with "This ends" for its red panel: "Claude in         |
|                                  | ``<project>`` · window <first 8>" and "Process ``<pid>`` · idle ``<age>``"    |
|                                  | (the age only when the last activity is known), "Checked just now" with its   |
|                                  | two lines, Cancel first, "Close window" in red, and the command behind "Exact |
|                                  | command". The sentence carries the ``claude --resume`` note IDEA_025 asks for |
+----------------------------------+-------------------------------------------------------------------------------+
| What runs                        | ``invariant oracle close-host <host> --pid N --start TOKEN [--tty ttysNNN]``, |
|                                  | a ``run`` step in the project root. It checks every fact again, sends one     |
|                                  | SIGTERM, waits ``oracle.chain.kill_after`` (10 s), then sends SIGKILL to the  |
|                                  | one pid still running (ADR-042 D2, ruling 9), and closes the tab only once    |
|                                  | Claude has gone, asking a tab still busy with Claude's lingering children     |
|                                  | again for up to 5 s (BUG_098; oracle.md, "Close host")                        |
+----------------------------------+-------------------------------------------------------------------------------+
| The result                       | A refusal is the "Why" panel ("invariant said: nothing was done: process      |
|                                  | 41001 has already exited"). A close that ran shows "What happened", the       |
|                                  | command's last line: "Claude ended, and its Terminal tab closed.", "… its     |
|                                  | Terminal window closed.", "Claude ended, and no Terminal tab is left on       |
|                                  | ``<tty>``: its window closed with it, or was already closed." (IDEA_035),     |
|                                  | "Claude ended; the window was left open because …", or the Automation         |
|                                  | sentence. The job's ``words`` gain ``outcome`` (``panel.outcome_words``),     |
|                                  | empty for every other step. The audit log's done line keeps only that         |
|                                  | outcome's code, ``tab`` (BUG_098; state_model.md, "The web actions' audit     |
|                                  | log")                                                                         |
+----------------------------------+-------------------------------------------------------------------------------+
| A window that fails a close      | No pill; its row's line gains "· cannot close from here: ``<why>``" after the |
| guard (BUG_099)                  | window, by the step's ``reason`` (``panel._NO_CLOSE``): ``close_ps``          |
|                                  | "invariant could not read its process", ``close_start`` "invariant could not  |
|                                  | read when its process started", ``close_newer`` "its process may be a newer   |
|                                  | one", ``close_records`` "invariant could not read Claude's process records",  |
|                                  | ``close_other`` "its process now runs another Claude conversation",           |
|                                  | ``close_cwd`` "invariant could not read its folder", ``close_not_rooted`` "it |
|                                  | was started outside this project", ``close_claimed`` "a session in another    |
|                                  | project uses it". The generic "start or resume" line is left to the rows no   |
|                                  | guard applies to                                                              |
+----------------------------------+-------------------------------------------------------------------------------+
| A conflict row                   | "Its process ids disagree" on the leftovers screen, and "process ids          |
|                                  | disagree: attention 3 (gone), record 4 (alive)" under Technical details,      |
|                                  | instead of "process id not recorded". Never a Needs you card from its         |
|                                  | attention record's wait: a prompt one window raised is not shown as pending   |
|                                  | once two windows hold the session (BUG_176, :need:`DEC_ADR_007_B176`)         |
+----------------------------------+-------------------------------------------------------------------------------+
| Close beside Attach (a known     | Not offered. A row has one step, the one ``recommend`` derives, and the       |
| gap)                             | confirm and the action are keyed by the row alone (ADR-008 D9), so a window   |
|                                  | offered "Attach…" cannot also reach "Close…" from the panel. A second action  |
|                                  | per row needs the route of its own that "More actions" waits for: a step      |
|                                  | selector bound into the nonce, re-derived on the server, and a second pill on |
|                                  | the leftovers row. Until then the unique-attach rule keeps Attach rare, and a |
|                                  | window that is attached can be closed through its session. Asked for          |
|                                  | 2026-10-25; left for increment 7                                              |
+----------------------------------+-------------------------------------------------------------------------------+

As built for IDEA_035: a host in a polluted Terminal.app
--------------------------------------------------------

A Claude window whose own environment inherited ``CLAUDE_CODE_CHILD_SESSION``
or ``COLORTERM=truecolor`` from its Terminal.app (oracle.md, "What a host
inherited from its terminal") raises ``inherited_env``, an info marker that
never alerts and moves no card between groups. A session's card shows the
chip "Terminal.app needs a restart" in the idle tone, and its detail the
sentence in the States table above, so the cause of the white blocks and the
missing transcript, and the cure, reach the phone. A leftover window's row
ends with "· Terminal.app needs a restart: quit it fully and relaunch it
from the Dock", after any close guard. The variable names stay out of the
panel's words; the signal's detail, the TUI and ``doctor`` carry them. A close
that finds no Terminal tab once Claude has ended now says "Claude ended, and
no Terminal tab is left on ``<tty>``: its window closed with it, or was already
closed.", because a window invariant launched ends with its Claude.

As built in IDEA_030 increment 2
--------------------------------

Start a new session from the phone (ADR-009 D16). Where the build decided
what this page and IDEA_030 left open:

+----------------------------------+---------------------------------------------------------+
| Question                         | As built                                                |
+==================================+=========================================================+
| Where the per-project shortcut   | The overview groups by attention, not by project, so    |
| lives                            | there is no project header to put it on. A **Projects** |
|                                  | section after the leftovers card lists every registered |
|                                  | project (the snapshot's list, so an unregistered folder |
|                                  | is never offered) with its open sessions counted, the   |
|                                  | paused ones named (BUG_092), and a "New session…" pill  |
+----------------------------------+---------------------------------------------------------+
| The top bar's button             | "New session…": it opens a confirm, so it ends with "…" |
|                                  | (the wording rule above)                                |
+----------------------------------+---------------------------------------------------------+
| The routes                       | ``GET /api/start/confirm?project=<key>&label=&prompt=`` |
|                                  | answers the sheet and a nonce;                          |
|                                  | ``POST /api/start {project, nonce}`` starts it, from    |
|                                  | this page's ``Origin`` only. A server without a         |
|                                  | starter, and a read-only one, answers neither, and the  |
|                                  | view's ``start`` is ``null`` (oracle.md, "From the      |
|                                  | phone")                                                 |
+----------------------------------+---------------------------------------------------------+
| How the name is shown before the | The Mac answers it: the slug and the ``-2`` suffix are  |
| start                            | ``startsession.session_name``'s, never the page's. The  |
|                                  | page asks again after each pause in the typing, and     |
|                                  | "Start session" waits for the answer                    |
+----------------------------------+---------------------------------------------------------+
| When the card ends               | When ``startsession.find_started`` finds a live host in |
|                                  | the project whose ``launched_name`` is the name.        |
|                                  | ``RemoteActions.observe`` marks the job ``appeared`` on |
|                                  | each state read, so a window that appeared and closed   |
|                                  | again leaves nothing rather than a false "did not       |
|                                  | appear"                                                 |
+----------------------------------+---------------------------------------------------------+
| Where the window is drawn once   | Its orphan-host row, titled by the name, under Working  |
| seen                             | while its orphan class is ``active`` (alive and heard   |
|                                  | from within the hour); it is not also counted as a      |
|                                  | leftover. Quiet longer than that, it is a leftover      |
|                                  | again. A session that took the window is drawn as that  |
|                                  | session                                                 |
+----------------------------------+---------------------------------------------------------+
| The minute                       | ``panel.START_APPEARS_WITHIN``, 60 s from the start,    |
|                                  | against the document's own ``now``, so a stale snapshot |
|                                  | never fails a start early                               |
+----------------------------------+---------------------------------------------------------+
| How long a failure stays         | ``panel.START_FAILURE_SHOWN``, an hour from the start;  |
|                                  | after it the audit log has it                           |
+----------------------------------+---------------------------------------------------------+
| Where the starts are kept        | With every action's result, in ``RemoteActions``'       |
|                                  | memory (the last 20 per server), so a pending start     |
|                                  | survives a page refresh and a reload, and is listed for |
|                                  | its device only. A restart of the server forgets it, as |
|                                  | it forgets any result (the audit log keeps both lines)  |
+----------------------------------+---------------------------------------------------------+
| A launch that failed             | The job's own "Why", quoting invariant's sentence       |
|                                  | ("invariant said: the launch did not start a successor: |
|                                  | …"); the card's line is the same sentence               |
+----------------------------------+---------------------------------------------------------+

As built for ADR-027 increment 3: the chain on the phone
--------------------------------------------------------

The chain's cards, its line on each project's row and the project Chain
screen (ADR-027 rulings 14 to 16, D31 to D37), drawn from this page's tokens
and components. Where the build decided what the rulings left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where the chain comes from       | ``oracle/chainview.ChainReader``, which the CLI hands |
|                                  | the page's ``RemoteActions``: on every                |
|                                  | ``/api/state``, the chain ledger without its lock,    |
|                                  | each project's queue and the weekly-usage hold. The   |
|                                  | panel words it into ``view.chain`` (each project's    |
|                                  | screen), ``view.projects`` (each row's chain line)    |
|                                  | and the Needs-you cards. Without a reader, both are   |
|                                  | ``null`` and no chain card is drawn                   |
+----------------------------------+-------------------------------------------------------+
| How an action is named           | ``<project key>|chain:<action>[:<entry or item>]``,   |
|                                  | the greenlight's ``oracle|chain:greenlight``. The     |
|                                  | page sends it to ``/api/confirm`` and ``/api/act`` as |
|                                  | a row's key, and nothing else (ruling 14)             |
+----------------------------------+-------------------------------------------------------+
| A button is drawn when           | the read offers the action now (``offered``), and the |
|                                  | page may act; the server derives a step for nothing   |
|                                  | else, so the button and the run never disagree        |
+----------------------------------+-------------------------------------------------------+
| A queue that changes under a     | The step carries the position the read saw            |
| confirm                          | (``--if-queued-at``): a step derived differently at   |
|                                  | the press is a 409, and the queue refuses a moved or  |
|                                  | started entry under its lock (exit 2, "nothing was    |
|                                  | moved")                                               |
+----------------------------------+-------------------------------------------------------+
| Which proposals are cards        | Those the chain step made and that are still open:    |
|                                  | the ledger's ``proposed``, its entry still queued or  |
|                                  | its item named by no entry. Every queued propose      |
|                                  | entry is on the Chain screen with Start… whether or   |
|                                  | not the step has reached it. Since ADR-043 increment  |
|                                  | 5, less a proposal with nothing to press              |
+----------------------------------+-------------------------------------------------------+
| A stall's card                   | Only once the nudge did not clear it ("Still          |
|                                  | stalled") or could not be made ("Not nudged"); the    |
|                                  | three actions sit with Details in a two-column grid.  |
|                                  | Before that the Chain screen's Now says it, and the   |
|                                  | session's own Problems card says it is stalled        |
+----------------------------------+-------------------------------------------------------+
| The usage card                   | One, for every project, while the step has said the   |
|                                  | hold and it still holds. Go ahead… only for an        |
|                                  | unknown reading; over the cap it shows the            |
|                                  | percentages and no button. Its Details is a detail    |
|                                  | view, the reading under Technical details             |
+----------------------------------+-------------------------------------------------------+
| A pause's reason                 | Said by who paused it; the reason itself, which can   |
|                                  | quote a report's note or a triage's failure, only     |
|                                  | under Technical details                               |
+----------------------------------+-------------------------------------------------------+
| Waiting                          | A fifth status beside ruling 15's examples: work is   |
|                                  | queued and nothing holds it but one at a time, a cap  |
|                                  | or the hours                                          |
+----------------------------------+-------------------------------------------------------+
| Move up and down                 | Two 44 px icon buttons with a chevron, labelled "Move |
|                                  | Q5 up…" and "Move Q5 down…" for a screen reader, so   |
|                                  | the row keeps room for its text at 390 px             |
+----------------------------------+-------------------------------------------------------+
| One action per project           | A chain action's job is keyed by the project's chain, |
|                                  | so a second one waits for the first's result          |
+----------------------------------+-------------------------------------------------------+
| A project gone from the read     | Its Chain screen falls back to the overview, as a     |
|                                  | detail whose session has gone does                    |
+----------------------------------+-------------------------------------------------------+

As built for ADR-027 increment 4: web push
------------------------------------------

The Notifications row (ruling 17, :need:`DEC_ADR_027_D41`,
:need:`DEC_ADR_027_D42`), drawn from this page's tokens and components with
no mockup round, as ruling 16 has it. Where the build decided what the
ruling left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The overview's last block, after Projects: a section  |
|                                  | label and one list row with a row pill, the           |
|                                  | components the Projects section already uses. It is   |
|                                  | this device's setting, so it is not a card and never  |
|                                  | joins Needs you                                       |
+----------------------------------+-------------------------------------------------------+
| Confirm                          | None. Turning push on runs nothing on the Mac; the    |
|                                  | browser's own permission prompt is the confirm, and   |
|                                  | it must come from the tap itself, which a sheet's     |
|                                  | second tap would not keep on every browser. The pill  |
|                                  | is named for the deed, without "…"                    |
+----------------------------------+-------------------------------------------------------+
| What the server knows            | ``view.push``: whether the Mac offers push now, why   |
|                                  | not (``line``), the VAPID public key, whether this    |
|                                  | device has a subscription, and the row's line while   |
|                                  | it is on (``line_on``, with the last delivery error   |
|                                  | when there was one). ``null`` from a server built     |
|                                  | without push, and then no row                         |
+----------------------------------+-------------------------------------------------------+
| What only the browser knows      | Whether it has the push API (none: "This browser      |
|                                  | cannot receive them", or, on an iPhone outside the    |
|                                  | home-screen app, "Add this page to your Home          |
|                                  | Screen…"), whether the permission is blocked, and     |
|                                  | whether this browser holds a subscription, read again |
|                                  | on every refresh. The row says On only when the Mac   |
|                                  | has this device's subscription and this browser holds |
|                                  | one; the words are ``WORDS``'                         |
+----------------------------------+-------------------------------------------------------+
| The service worker               | Registered once the Mac offers push, from             |
|                                  | ``/sw.js`` (scope ``/``). It shows a push's title,    |
|                                  | its subtitle and message as the body, silent when the |
|                                  | Mac's banner is, with the 192-pixel icon; a tap       |
|                                  | focuses the open panel, else opens it                 |
+----------------------------------+-------------------------------------------------------+
| A key the browser subscribed     | Subscribing again with the Mac's key fails; the       |
| with before                      | script drops the old subscription and subscribes once |
|                                  | more                                                  |
+----------------------------------+-------------------------------------------------------+
| Turn off                         | Unsubscribes this browser and asks the Mac to drop    |
|                                  | that endpoint (every one of the device's when the     |
|                                  | browser holds none); allowed over plain HTTP too, so  |
|                                  | a device can always leave                             |
+----------------------------------+-------------------------------------------------------+

What could not be checked here, and is owed on a phone: that iOS sends the
device's cookie when it fetches ``/sw.js`` (the service worker sits behind the
token, ADR-008 D4, as the manifest and icons do), and that a push reaches the
home-screen app and shows its text.

As built for ADR-037 increment 1: Signatures
--------------------------------------------

The Signatures section (:need:`DEC_ADR_037_D9`), drawn from this page's
tokens and components with no mockup round, as the Notifications row was.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The overview, after Projects and before               |
|                                  | Notifications: a section label, one card per open     |
|                                  | request, then a list row for this device's passkey    |
+----------------------------------+-------------------------------------------------------+
| A request's card                 | The project as the kicker, the command as the title,  |
|                                  | every shown line in the inset block (monospace, set   |
|                                  | with ``textContent``), the question as the note, the  |
|                                  | signer, and a primary "Sign…" button. The passkey's   |
|                                  | own sheet (Face ID) is the confirm, so there is no    |
|                                  | second sheet. The tap's first deed is                 |
|                                  | ``navigator.credentials.get``: the request's          |
|                                  | challenge is already in the view                      |
+----------------------------------+-------------------------------------------------------+
| The tap's user activation        | WebKit opens the passkey sheet only for a             |
|                                  | ``navigator.credentials`` call made inside the tap's  |
|                                  | transient user activation; a modal prompt, an awaited |
|                                  | round trip or a ``.then`` before it spends it, and    |
|                                  | then no sheet appears (BUG_175,                       |
|                                  | :need:`DEC_ADR_037_B175`). So neither handler asks,   |
|                                  | fetches or waits before its credential call           |
+----------------------------------+-------------------------------------------------------+
| Register                         | Under the passkey row, a row with a field for the     |
|                                  | signer's name (as rulings are given, ``--by``; 1 to   |
|                                  | 64 characters) and the "Register…" pill. No modal     |
|                                  | prompt. The creation options, and with them one       |
|                                  | challenge, are fetched before the tap: when the field |
|                                  | takes focus or a name is typed, and again on a        |
|                                  | refresh once those held could not outlast the         |
|                                  | passkey sheet (the challenge lives the ``seconds``    |
|                                  | the options carry, 5 minutes; the sheet up to 2, so   |
|                                  | options are held for at most 2½ minutes). A tap takes |
|                                  | the held options, once, so its first deed is          |
|                                  | ``navigator.credentials.create``, and the next        |
|                                  | attempt fetches a new challenge. With no name, or no  |
|                                  | fresh options yet, the tap says so under the field    |
|                                  | and creates nothing. The row then says the line to    |
|                                  | run at a terminal: ``invariant guidelines signer add  |
|                                  | <id>``                                                |
+----------------------------------+-------------------------------------------------------+
| The name field and the refresh   | While the field has focus a refresh does not redraw   |
|                                  | the overview, as an "Other" answer's field, so the    |
|                                  | caret stays; leaving the field draws nothing at once  |
|                                  | (the tap that left it must still find its pill), the  |
|                                  | next refresh does. A tap on Register… ends the hold.  |
|                                  | iOS leaves focus on a field when a button is tapped,  |
|                                  | so any touch or pointer-down off the field also ends  |
|                                  | the hold, with no redraw at that moment: the overview |
|                                  | cannot stay frozen                                    |
+----------------------------------+-------------------------------------------------------+
| Registered signers               | Once a signer is added at the terminal, its pending   |
|                                  | registration's line goes, and the passkey row's line  |
|                                  | names every registered signer instead of inviting a   |
|                                  | first registration: "Signs as Ada (added 2026-12-02). |
|                                  | Register… adds another device." The view carries      |
|                                  | each signer's name and date (``registered``), never   |
|                                  | its key (:need:`DEC_ADR_037_S1`)                      |
+----------------------------------+-------------------------------------------------------+
| Not offered                      | Over plain HTTP the row says why and offers nothing;  |
|                                  | a browser without WebAuthn says so                    |
+----------------------------------+-------------------------------------------------------+
| After a tap                      | "Signed" in the card's note; the card goes once the   |
|                                  | command has spent the request                         |
+----------------------------------+-------------------------------------------------------+
| A failure                        | Shown prominently with its reason, never only in a    |
|                                  | row's line: a problem-coloured inset (``role=alert``) |
|                                  | in the request's card for a signature ("Not signed:   |
|                                  | …"), and under the passkey's rows for a registration  |
|                                  | ("No passkey was made: …"), the browser's error name  |
|                                  | with its message (``NotAllowedError: …``) or the      |
|                                  | Mac's refusal                                         |
+----------------------------------+-------------------------------------------------------+

What could not be checked here, and is owed on a phone: creating a passkey in
iCloud Keychain from the page on the Mac's Tailscale name, and signing a
request with Face ID.

As built for ADR-037 increment 3: Approve…
------------------------------------------

A further device's passkey approved by a device that already signs under the
same name (:need:`DEC_ADR_037_D12`, :need:`DEC_ADR_037_D15`), drawn from the
same tokens and components, with no mockup round.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The pending registration's row in the Signatures      |
|                                  | section, under the passkey rows                       |
+----------------------------------+-------------------------------------------------------+
| An approvable registration       | Its line reads "Approve on a device that signs as     |
|                                  | {name}, or run this at a terminal on the Mac:" above  |
|                                  | the terminal line, with an "Approve…" pill. Only a    |
|                                  | device holding one of the name's keys can sign it;    |
|                                  | the passkey sheet offers only those keys              |
+----------------------------------+-------------------------------------------------------+
| Any other registration           | A new name, an expired or spent registration, or one  |
|                                  | filed before increment 3 keeps "Run this at a         |
|                                  | terminal on the Mac to add {name}'s key:" and no pill |
+----------------------------------+-------------------------------------------------------+
| The tap                          | Its first deed is ``navigator.credentials.get`` with  |
|                                  | the challenge already in the view (BUG_175's rule)    |
+----------------------------------+-------------------------------------------------------+
| After a tap                      | "Approved: {name}'s new key signs from now on." as a  |
|                                  | note; the row goes on the next refresh, and the       |
|                                  | passkey row then names the signer's date as before    |
+----------------------------------+-------------------------------------------------------+
| A failure                        | A problem inset (``role=alert``) under the passkey    |
|                                  | rows: "Not approved: …", the browser's error or the   |
|                                  | Mac's refusal, which names the terminal line where    |
|                                  | the Mac cannot write the user config                  |
+----------------------------------+-------------------------------------------------------+

Owed on a phone, as for increment 1: approving a second device's passkey with
the first device's Face ID.

ADR-037 increment 5: a verdict request's card (retired)
-------------------------------------------------------

The "Verdicts to sign" card (rulings 12 and 13, :need:`DEC_ADR_037_D18`)
listed a review agent's verdicts in one request, each with Reject… and a
note, Keep, one "Sign {n} kept…" and Send back. ADR-040 increment 5 retired
it with its command and routes (:need:`DEC_ADR_040_D10`,
:need:`DEC_ADR_040_I5`), with its twelve words: the Signatures section shows
only rulings' cards. Its inset (``verdictInset``) lives on as the Recent
reviews feed's, where the user sees every recorded verdict after the fact.

ADR-037 increment 8: Decline… on a ruling's card
------------------------------------------------

A ruling the user will not give is declined on the page, ending the
command's wait (rulings 25 to 27, :need:`DEC_ADR_037_D30`), drawn from the
same tokens and components with no mockup round, as Approve… and Reject…
were.

+----------------------------------+-------------------------------------------------------+
| Question                         | Design                                                |
+==================================+=======================================================+
| Where it lives                   | Every ruling's card in the Signatures section: a      |
|                                  | guideline ruling, ``queue add --model``, ``queue      |
|                                  | model`` and a ``session next`` continuation. A        |
|                                  | pending registration's row gets nothing               |
+----------------------------------+-------------------------------------------------------+
| Decline…                         | A secondary button ("btn") beside the primary         |
|                                  | "Sign…", in the same button row, while the request is |
|                                  | unsigned and the section offers signing. It needs no  |
|                                  | passkey, so it shows where the browser cannot use     |
|                                  | passkeys too                                          |
+----------------------------------+-------------------------------------------------------+
| The note                         | The tap opens an inline field under the card ("Why,   |
|                                  | for the agent (optional)", at most 280 characters)    |
|                                  | with a "Decline" pill. An empty note declines with    |
|                                  | none. While the field has focus a refresh does not    |
|                                  | redraw the overview, as the rejection's field; a      |
|                                  | touch off it ends the hold                            |
+----------------------------------+-------------------------------------------------------+
| After a tap                      | "Declined. The command stops and the agent reads your |
|                                  | note." as the card's note; the card goes on the next  |
|                                  | refresh, since a declined request is no longer open   |
+----------------------------------+-------------------------------------------------------+
| A failure                        | A problem inset (``role=alert``) in the card: "Not    |
|                                  | declined: …", the Mac's refusal (signed, expired or   |
|                                  | declined already)                                     |
+----------------------------------+-------------------------------------------------------+

Owed on a phone: declining a waiting ruling with a note, and seeing the agent
quote it.

As built for ADR-040 increment 3: Recent reviews
------------------------------------------------

**Replaced by ADR-043 increment 3** (:need:`DEC_ADR_043_I3`): the section,
its tile, its "New" chip and the browser's store below are gone, and the
landings are on the Reviews screen ("As built in ADR-043 increment 3"
below). What follows records the feed as it was built. Its opened card and
its verdicts' insets went too, with ADR-043 increment 4, which gives a
landing its own screen ("As built in ADR-043 increment 4" below).

The Recent reviews feed (ADR-040 ruling 7, :need:`DEC_ADR_040_D8`,
:need:`DEC_ADR_040_I3`), drawn from this page's tokens and components with
no mockup round, reusing the verdict card's inset (ADR-037 D18). Read-only:
it offers no action, and nothing a person does here is sent to the Mac.
Increment 4 adds its one action, Overturn… ("As built for ADR-040
increment 4" below).

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The overview, after Projects and before Signatures: a |
|                                  | section label "Recent reviews" (anchor ``reviews``)   |
|                                  | and one card per landing, newest first. Each          |
|                                  | project's Chain screen: the same cards for that       |
|                                  | project, after its Queue                              |
+----------------------------------+-------------------------------------------------------+
| A card, closed                   | A card that is a disclosure (``<details>``): the      |
|                                  | project as the kicker with the landing's age on the   |
|                                  | right, as a full card's meta row; the session's name  |
|                                  | as the title; a "New" chip (working tone) while this  |
|                                  | browser has not opened it; a note line, "Commit       |
|                                  | <12 characters> · <n> verdicts · <k> fail", or        |
|                                  | "Commit not recorded" for a landing made before the   |
|                                  | commit was recorded, and "No verdicts recorded" for   |
|                                  | a landing with none                                   |
+----------------------------------+-------------------------------------------------------+
| A card, opened                   | Reads ``GET /api/review?id=<landing>`` ("Reading…"    |
|                                  | until it answers) and draws one inset per verdict:    |
|                                  | "<rule> · <status>" as its head, the evidence lines   |
|                                  | (citations as ``path first-last``, tests, the N/A     |
|                                  | condition) in monospace, the note, "Read: …" when the |
|                                  | verdict says what was read, and "Judged by <agent>    |
|                                  | on <model>" from the host's stamp ("Judged by         |
|                                  | <agent>", or "Not stamped"). The verdict card's own   |
|                                  | inset (``verdictInset``), with no Reject…: every word |
|                                  | set with ``textContent``. An opened card stays open   |
|                                  | across a refresh, as a disclosure does                |
+----------------------------------+-------------------------------------------------------+
| The unseen count                 | The Reviews tile: the cards whose landing this        |
|                                  | browser has not opened, counted from the card ids the |
|                                  | view gives the tile (``unseen``). Opening a card      |
|                                  | marks it, in the browser's own storage (at most 500   |
|                                  | landings), and the count and its chip clear at once.  |
|                                  | No acknowledgement, nothing written on the Mac,       |
|                                  | nothing held; a browser without storage counts for    |
|                                  | the page's life only                                  |
+----------------------------------+-------------------------------------------------------+
| The window                       | Each project's ``oracle.reviews.days`` (14 by         |
|                                  | default). An empty section says "No landings in the   |
|                                  | last {days} days." with the longest window read       |
+----------------------------------+-------------------------------------------------------+
| A failed read                    | The reader raising: the section says "The reviews     |
|                                  | cannot be read: …" and the rest of the page draws.    |
|                                  | One project unreadable: a line naming it and why,     |
|                                  | above the other projects' cards. A verdict read that  |
|                                  | fails: a problem inset (``role=alert``) in the card,  |
|                                  | "Could not read the verdicts: …", and the next        |
|                                  | opening reads again                                   |
+----------------------------------+-------------------------------------------------------+

The labels join ``panel.WORDS``: "Reviews", "Recent reviews", "New",
"Commit {commit}", "Commit not recorded", "{n} verdicts", "{n} fail", "No
verdicts recorded", "No landings in the last {days} days.", "The reviews
cannot be read: {error}", "Read: {what}", "Reading…", "Could not read the
verdicts: {error}", "Judged by {agent} on {model}", "Judged by {agent}",
"Not stamped". Which landings this browser opened is kept under the storage
key ``invariant-oracle-reviews-seen``.

As built for ADR-040 increment 4: Overturn…
--------------------------------------------

A recorded verdict overturned from the feed (ADR-040 ruling 6,
:need:`DEC_ADR_040_D9`, :need:`DEC_ADR_040_I4`), drawn from this page's
tokens and components with no mockup round: Reject…'s inline field and the
confirm sheet a Chain screen action opens. The feed itself stays as
increment 3 built it; this is its one action, and it runs a CLI step on the
Mac, as the queue's actions do. The oracle writes nothing itself. Since
ADR-043 increment 4 the action sits in an opened row of a landing's Passed
list, its field drawn at once, with no pill to open it first ("As built in
ADR-043 increment 4" below); which verdict offers it, the key, the confirm,
the step and the result are as here.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | An opened review card, in the head of each verdict    |
|                                  | the read offers it on: the latest verdict of its rule |
|                                  | in that landing, with status pass or na, where the    |
|                                  | page may act. A fail, an earlier verdict of a rule    |
|                                  | and the user's own overturn carry nothing             |
+----------------------------------+-------------------------------------------------------+
| Overturn…                        | A pill in the verdict's head. It opens a field under  |
|                                  | the verdict, "Why, for the session" (1 to 280         |
|                                  | characters, one line), with an "Overturn…" pill; an   |
|                                  | empty note says "Write why, so the session can act on |
|                                  | it." and asks nothing. While the field has focus a    |
|                                  | refresh does not redraw the page, as Reject…'s field; |
|                                  | a touch off it ends the hold                          |
+----------------------------------+-------------------------------------------------------+
| The confirm                      | Screen 3's sheet over the screen it came from:        |
|                                  | "Overturn <rule>?", the sentence "Files a follow-up   |
|                                  | for <rule> in <project> with your note and the        |
|                                  | verdict's citations, and queues it at the head, to    |
|                                  | run on its own. Nothing else changes.",               |
|                                  | the Command block (``invariant guidelines verdicts    |
|                                  | overturn <session> <rule> --note …``) in the          |
|                                  | project's main checkout, and "Overturn". No passkey:  |
|                                  | it only tightens                                      |
+----------------------------------+-------------------------------------------------------+
| What the server binds            | The key, ``<project>|review:overturn:<session>:       |
|                                  | <rule>``, travels with the note to                    |
|                                  | ``/api/confirm``; the server reads the landing again  |
|                                  | and derives the step itself, and the nonce binds the  |
|                                  | step with the note. ``/api/act`` carries the key and  |
|                                  | the nonce only; a step derived differently at the     |
|                                  | press (the verdict superseded, the landing out of the |
|                                  | window) is not run. One overturn per landing at a     |
|                                  | time                                                  |
+----------------------------------+-------------------------------------------------------+
| The result                       | Screen 5's sheet, as every action's, its deed         |
|                                  | "Overturn"; a refusal (overturned already, a fail     |
|                                  | already) is the command's own line under "Why".       |
|                                  | Audited in the actions log, as every action is        |
+----------------------------------+-------------------------------------------------------+
| An overturn record               | The user's fail recorded before a merge shows in that |
|                                  | landing's card with "Overturned by the user" in place |
|                                  | of its judged-by line                                 |
+----------------------------------+-------------------------------------------------------+

The labels join ``panel.WORDS``: "Overturn…", "Why, for the session",
"Write why, so the session can act on it.", "Overturned by the user".

Owed on a phone: overturning a verdict from the home-screen app and seeing
the follow-up at the head of the project's queue.

As built for ADR-042 increment 5: Open in Terminal
--------------------------------------------------

A window invariant launched runs in a detached tmux session (ADR-042
increment 4); this puts it on the Mac's screen when the user wants to take
over there (:ref:`ruling 1 <adr-042-ruling-1>`, :need:`DEC_ADR_042_D4`,
:need:`DEC_ADR_042_I5`). Drawn from this page's tokens and components with
no mockup round: the detail's secondary button, as "Open conversation" is,
and the safe confirm sheet. It runs a CLI step on the Mac, ``invariant
oracle attach``; the oracle opens nothing itself and imports nothing of
``hosts/``.

.. mermaid::

   sequenceDiagram
       participant Phone as Page (detail)
       participant Server as webactions
       participant CLI as invariant oracle attach
       participant Tmux as tmux
       participant Term as Terminal (Mac)
       Phone->>Server: confirm <row key>|attach
       Server->>Server: fresh scan; attach.derive (live window, attach set)
       Server-->>Phone: "Open it in Terminal?" + nonce
       Phone->>Server: act (key, nonce)
       Server->>CLI: invariant oracle attach <host id>, in the project root
       CLI->>CLI: scan again; attach.find (refuses any window not in an invariant- session)
       CLI->>Tmux: has-session -t =invariant-<name>
       CLI->>Term: open_window "exec env -u TMUX tmux attach-session -t =invariant-<name>"
       Note over Term,Tmux: closing the window detaches the client; Claude goes on

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | A session's detail, under "Open conversation": "Open  |
|                                  | in Terminal…", a secondary button, where the page may |
|                                  | act and the row's current window is alive in a tmux   |
|                                  | session invariant named (the host's ``attach``). A    |
|                                  | row waiting on a prompt offers it too: the Mac's      |
|                                  | window is where that prompt is answered. A Terminal   |
|                                  | window, a gone one and a leftover on the leftovers    |
|                                  | screen (one pill per row) offer nothing; the CLI      |
|                                  | attaches a leftover                                   |
+----------------------------------+-------------------------------------------------------+
| The confirm                      | Screen 3's safe sheet: "Open it in Terminal?", the    |
|                                  | sentence "Opens a Terminal window on the Mac showing  |
|                                  | this Claude window ({window}). Closing that window    |
|                                  | only detaches it; Claude keeps running.", the Command |
|                                  | block (``invariant oracle attach <host id>``) in the  |
|                                  | project's main checkout, and "Open in Terminal"       |
+----------------------------------+-------------------------------------------------------+
| What the server binds            | The key, the row's own key with ``|attach`` after it, |
|                                  | goes to ``/api/confirm``; the server reads the        |
|                                  | machine again and derives the step itself. ``/api/    |
|                                  | act`` carries the key and the nonce only; a step      |
|                                  | derived differently at the press (the window gone,    |
|                                  | another window bound) is not run. The job is keyed by |
|                                  | the row: one action on the row at a time              |
+----------------------------------+-------------------------------------------------------+
| The result                       | Screen 5's sheet, its deed "Open in Terminal", and a  |
|                                  | line in the row's Recent; a refusal (the window not   |
|                                  | in an invariant- tmux session any more, Terminal's    |
|                                  | Automation prompt refused) is the command's own line  |
|                                  | under "Why". Audited in the actions log, as every     |
|                                  | action is                                             |
+----------------------------------+-------------------------------------------------------+

The labels join ``panel.WORDS`` and the step table: "Open in Terminal…",
"Open it in Terminal?", "Open in Terminal".

Owed on a phone: opening a running tmux session from the home-screen app and
seeing the Terminal window on the Mac.

As built for ADR-027 increment 5: the backlog on the queue
----------------------------------------------------------

The queue now holds the backlog (rulings 18 to 20, :need:`DEC_ADR_027_D52`).
Nothing new is drawn: a mirrored entry is a queue row like any other, with
move up, move down and Remove…, and the words below join ``panel.WORDS``'s
chain set. Removing a mirrored entry keeps it off the queue until its item
closes and opens again (:need:`DEC_ADR_027_D46`).

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Queue row, secondary line        | "Added from the backlog" for an entry the    |
|                                  | mirror wrote (in place of "Added by …");     |
|                                  | "Serves <item>" when the entry serves one;   |
|                                  | "Reproduction saw nothing (N of 2 runs)"     |
|                                  | after a reproduce-first run that recorded    |
|                                  | nothing. In that order, after "Offered,      |
|                                  | never started on its own" and the triage and |
|                                  | retry words, joined by " · "                 |
+----------------------------------+----------------------------------------------+
| Queue row, secondary line (ruling| "Waits on <ids>": the entry's dependencies   |
| 22, DEC_ADR_027_D70)             | not yet finished, in the order declared,     |
|                                  | joined by ", "; after the triage and retry   |
|                                  | words and before "Serves <item>". Absent     |
|                                  | once every one is finished                   |
+----------------------------------+----------------------------------------------+
| Queue row, Remove… (ruling 22)   | Not drawn on an entry a queued entry waits   |
|                                  | on: ``queue remove`` would refuse it         |
+----------------------------------+----------------------------------------------+
| Now card, the step's line        | "Reproducing in a window on the Mac" while a |
|                                  | reproduce-first start runs unstalled; a      |
|                                  | stall reads as before                        |
+----------------------------------+----------------------------------------------+
| Proposed, cards                  | A bug owing a live repro, or unseen twice,   |
|                                  | is a propose entry: its card and Start… are  |
|                                  | increment 3's                                |
+----------------------------------+----------------------------------------------+

As built for ADR-027 ruling 21: a landed window asks to close
-------------------------------------------------------------

A chained session that landed keeps its window, which holds its project
until it closes (IDEA_062, :need:`DEC_ADR_027_D61`). The oracle asks the
session itself; only when that cannot settle it does the phone ask the user.
Built from the panel's existing components with no mockup round (ruling 16):
one more card kind under Needs you, the Now card of the Chain screen, and the
two sheets. Every word below is ``panel``'s chain set.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs-you card                   | Kicker the project's name, title the work's  |
|                                  | ref, one needs chip "Window open", and a     |
|                                  | note: the why, then "Close ends it; Leave    |
|                                  | open keeps it, and the chain goes on beside  |
|                                  | it." (ADR-031 D13; it said "and the chain    |
|                                  | waits." before). The whys: "It landed, but   |
|                                  | did not answer when asked whether its window |
|                                  | may close." / "It landed, and said not yet N |
|                                  | times: “<note>”." / "It landed, but the      |
|                                  | oracle could not ask it: its Terminal tab    |
|                                  | was not found, or typing failed." / "It      |
|                                  | landed, and the oracle cannot tell whether   |
|                                  | you typed in its window since." / "It agreed |
|                                  | to close, but closing its window failed."    |
|                                  | The fallback why "It landed, and its window  |
|                                  | still holds the project." is gone (D13): a   |
|                                  | why the table does not know shows the note   |
|                                  | alone. Close… and Leave open… sit with       |
|                                  | Details in the stall card's two-column grid; |
|                                  | it ranks with a stall, its age from the      |
|                                  | notice. Fallback only: a window that ends    |
|                                  | itself never gets a notice                   |
+----------------------------------+----------------------------------------------+
| When it is a card                | Only once the oracle sent its notice (no     |
|                                  | answer, the last "not yet", an ask that      |
|                                  | could not be typed, a record it cannot read, |
|                                  | a close that failed). A window still being   |
|                                  | asked, closing on consent, left open, or the |
|                                  | user's own is no card: nothing is asked of   |
|                                  | the user                                     |
+----------------------------------+----------------------------------------------+
| Now card, the step's line        | "Landed · its window is asked to close once  |
|                                  | it is quiet" / "Landed · said not yet:       |
|                                  | “<note>”; asked again later" /               |
|                                  | "Landed · asked whether its window may       |
|                                  | close" / "Landed · closing its window, as it |
|                                  | agreed" / "Landed · its window is still open |
|                                  | and waits for you". Shown only while the     |
|                                  | chain follows no start. ADR-031 increment 4  |
|                                  | adds the lines for ``ending`` and            |
|                                  | ``ongoing`` and drops the two for a window   |
|                                  | left open or the user's, which are kept and  |
|                                  | no longer shown (below)                      |
+----------------------------------+----------------------------------------------+
| Close…                           | The destructive sheet (ruling 14, D37's):    |
|                                  | "Close Q5's window?", "This ends" with the   |
|                                  | window and its process from the fresh scan,  |
|                                  | or "Its window has already closed; nothing   |
|                                  | is ended"; Checked just now: "It is still    |
|                                  | the window where Q5 landed, and it still     |
|                                  | waits for you" · "Checked again the moment   |
|                                  | you press Close window"                      |
+----------------------------------+----------------------------------------------+
| Leave open…                      | The safe sheet, "Leave Q5's window open?",   |
|                                  | its place "In <project> › main checkout";    |
|                                  | its sentence ends "The chain goes on beside  |
|                                  | it." (ADR-031 D13)                           |
+----------------------------------+----------------------------------------------+
| Keys                             | ``<project key>|chain:close-window`` and     |
|                                  | ``|chain:leave-open``, offered only while    |
|                                  | the landed window waits for the user; the    |
|                                  | deeds are "Close window" and "Leave open"    |
+----------------------------------+----------------------------------------------+

As built for ADR-038 increment 2: stuck sessions and the waiting window
-----------------------------------------------------------------------

The oracle no longer pauses, nudges or asks (:need:`DEC_ADR_038_D7`), so the
phone loses the buttons that answered it and shows two new facts, built from
the panel's existing components with no mockup round (ADR-027 ruling 16):
a session that reported it is stuck, and the window that waits for work.
Every word below is ``panel``'s.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| A session's row and card         | The ``stuck`` signal with cause ``reported`` |
|                                  | (``oracle/signals``) on a session whose last |
|                                  | report is stuck, blocked or needs-user: the  |
|                                  | problem chip "Stuck", its sentence "It       |
|                                  | reported that it is stuck: <note>" (without  |
|                                  | a note, "It reported that it is stuck."),    |
|                                  | under Problems as built here; since ADR-043  |
|                                  | increment 6 under Needs you, its one card    |
|                                  | with Reply… (ruling 12)                      |
+----------------------------------+----------------------------------------------+
| Needs-you chain card             | One per stuck session of a project the       |
|                                  | chain reads: kicker the project's name,      |
|                                  | title the session's name, the needs chip     |
|                                  | "Stuck", the note "It reported               |
|                                  | <outcome>: <note>. The chain waits on it;    |
|                                  | nothing is paused." (without a note, the     |
|                                  | first sentence ends at the outcome). No      |
|                                  | button: the answer is in the session. Ranked |
|                                  | first, as a stall was. Withdrawn by ADR-043  |
|                                  | increment 6: the session's own card is the   |
|                                  | one card (ruling 12)                         |
+----------------------------------+----------------------------------------------+
| Projects row, the chain line     | " · a window waits for work" after the       |
|                                  | counts while the project has a waiting       |
|                                  | window; " · 1 stuck" or " · N stuck" while   |
|                                  | sessions are stuck                           |
+----------------------------------+----------------------------------------------+
| Chain screen, Now card           | With no chained start followed and a waiting |
|                                  | window: the title "A window waits for        |
|                                  | work", the line "<window name> runs          |
|                                  | invariant session next when the oracle tells |
|                                  | it the queue has work". No button            |
+----------------------------------+----------------------------------------------+
| Withdrawn                        | The stall card and its Continue…, Retry… and |
|                                  | Close… buttons and sheets; the landed        |
|                                  | window's "Window open" card, Close… and      |
|                                  | Leave open… and their keys                   |
|                                  | (``|chain:continue``, ``retry``, ``close``,  |
|                                  | ``close-window``, ``leave-open``), which a   |
|                                  | confirm now refuses as no chain action. The  |
|                                  | Now card's stall lines go; a landed window   |
|                                  | shows only its ``ending`` and ``ongoing``    |
|                                  | lines                                        |
+----------------------------------+----------------------------------------------+

As built for ADR-038 ruling 15: a job whose window is gone
----------------------------------------------------------

BUG_201 (:need:`DEC_ADR_038_D21`, :need:`DEC_ADR_038_D22`). The page said
"running Q1" of a job with no window. It now says that the chain is reopening
it, or that it is stuck and why; and, since ruling 16, what an idle chain
waits for before it starts its next work itself. No section, screen,
component or kind of row is new: a session's existing card carries one more
cause of an existing signal, and the chain line and the Chain screen carry six more statuses of
the kind they have, so no mockup is owed (guideline 7). Nothing here is a
second alert: the step's notice is the one (guideline 3). Every word is
``panel``'s; the reasons are one table, ``_LOST``, keyed by the chain's own.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| A session's row and card         | The ``stuck`` signal with cause ``window``,  |
|                                  | on the session of a followed job that        |
|                                  | nothing reopens on its own: under Problems,  |
|                                  | the first chip "Window gone", and its        |
|                                  | reason's sentence, which ends in where to    |
|                                  | act (guideline 1). It has no button; the     |
|                                  | detail's first line is the paused one. A job |
|                                  | whose next try is due keeps its "Paused"     |
|                                  | card: nobody is asked for anything           |
+----------------------------------+----------------------------------------------+
| The reasons                      | Tries spent: "Its Claude window closed, and  |
|                                  | three tries to reopen it did not hold.       |
|                                  | Resume the chain on its Chain screen to have |
|                                  | it tried again."                             |
|                                  | No conversation, no way to open a window, or |
|                                  | its work was started again: "Its Claude      |
|                                  | window closed, and …. On the Mac, resume the |
|                                  | session in a new window."                    |
|                                  | Beside: "Its window is on another            |
|                                  | conversation, or another window is open in   |
|                                  | its folder. On the Mac, go on in that window |
|                                  | or close it."                                |
|                                  | Unknown: "invariant cannot tell whether its  |
|                                  | window is still open. Look on the Mac: if it |
|                                  | is closed, resume the session in a new       |
|                                  | window."                                     |
+----------------------------------+----------------------------------------------+
| Projects row, the chain line     | "Chain: reopening <entry>" while a try is    |
|                                  | due and "Chain: stuck on <entry>" once none  |
|                                  | is.                                          |
|                                  | An idle chain (ruling 16): "Chain: starting  |
|                                  | soon" while its ten minutes run, "Chain:     |
|                                  | waiting for a window to close" while an open |
|                                  | window holds it, "Chain: not running" once   |
|                                  | its starts did not come up. The counts       |
|                                  | follow as before                             |
+----------------------------------+----------------------------------------------+
| Chain screen, chip               | "Reopening <entry>" and "Stuck on <entry>"   |
|                                  | (problem tone); "Starting soon" and "Waiting |
|                                  | for a window" (idle tone); "Not running"     |
|                                  | (needs tone)                                 |
+----------------------------------+----------------------------------------------+
| Chain screen, first line         | Reopening: "Nothing is asked of you. The     |
|                                  | chain reopens the window by itself."         |
|                                  | Stuck: "It waits for you. Until its window   |
|                                  | is back, this work does not go on and no     |
|                                  | other starts."                               |
|                                  | Starting soon: "Nothing is asked of you. The |
|                                  | next work starts by itself after ten quiet   |
|                                  | minutes."                                    |
|                                  | Waiting for a window: "Nothing is asked of   |
|                                  | you. If you leave that window open, the      |
|                                  | queued work waits."                          |
|                                  | Both add " You can start it yourself below." |
|                                  | where Start… is drawn.                       |
|                                  | Not running: "It waits for you to start it.  |
|                                  | Until you do, nothing here runs."            |
+----------------------------------+----------------------------------------------+
| Chain screen, going on           | The reason's sentence; a try due: "Its       |
|                                  | Claude window closed before the work was     |
|                                  | done. The chain reopens it by itself in a    |
|                                  | few minutes; pause the chain to keep it      |
|                                  | closed."                                     |
|                                  | Starting soon: "Nothing is running in        |
|                                  | <project>, so the next work in its queue     |
|                                  | starts by itself. Pause the chain to keep it |
|                                  | from starting."                              |
|                                  | A window: "The window <name> is open in      |
|                                  | <project>, so the queued work waits. It      |
|                                  | starts by itself ten minutes after that      |
|                                  | window closes." Its name is the session's,   |
|                                  | without its id, or the one it was launched   |
|                                  | with; without one, "A Claude window".        |
|                                  | Not running: "Nothing is running in          |
|                                  | <project>. <n> entries in a row did not      |
|                                  | start, so nothing more starts by itself      |
|                                  | until you start one."                        |
+----------------------------------+----------------------------------------------+
| A limit the user set holds it    | An idle chain that ``oracle.chain.hours``,   |
|                                  | ``oracle.chain.daily_cap`` or                |
|                                  | ``chain.machine_cap`` holds. The chip        |
|                                  | "Waiting for a limit" (idle tone), and by    |
|                                  | the limit:                                   |
|                                  | Hours: the line "Chain: waiting for its      |
|                                  | hours"; the first line "Nothing is asked of  |
|                                  | you. The queued work waits for the hours     |
|                                  | work may start in here, then starts by       |
|                                  | itself."                                     |
|                                  | Daily cap: "Chain: done starting for today"; |
|                                  | "Nothing is asked of you. This project has   |
|                                  | had its starts for today; the queued work    |
|                                  | starts by itself tomorrow."                  |
|                                  | Machine cap: "Chain: waiting for a session   |
|                                  | to end"; "Nothing is asked of you. As many   |
|                                  | sessions run on the Mac as you allow; the    |
|                                  | queued work starts by itself once one ends." |
|                                  | Each adds " You can start it yourself        |
|                                  | below." where Start… is drawn. Going on:     |
|                                  | "Nothing is running in <project>. A limit    |
|                                  | you set holds its queued work; Technical     |
|                                  | details names it." Technical details has the |
|                                  | setting and its figures. The weekly usage    |
|                                  | keeps its own words ("held …")               |
+----------------------------------+----------------------------------------------+
| Chain screen, Now card           | The entry's title as today, its line "It has |
|                                  | no window on the Mac"; an idle chain keeps   |
|                                  | its "Nothing is running" card with Start…,   |
|                                  | its line now "No session runs in <project>.  |
|                                  | You can start the queued work now."          |
+----------------------------------+----------------------------------------------+
| Several running tasks            | The Now card once per task, as one task's    |
| (:need:`DEC_ADR_046_D21`)        | looks today. Each task is filed as this page |
|                                  | files its session's row (``GROUPS``). It     |
|                                  | waits for the user: filed under Needs you,   |
|                                  | or its window is gone and nothing reopens    |
|                                  | it. It is reopening, or starting for its     |
|                                  | first ten minutes, or running: filed under   |
|                                  | Working. Any other, a silence, no row or a   |
|                                  | signal added later, may need a look: doubt   |
|                                  | is never called progress. The cards come in  |
|                                  | that order, waits, look, the rest; past      |
|                                  | three that are alike the rest are "Show <n>  |
|                                  | more", in place (guideline 4). The line and  |
|                                  | the chip count them: "Chain: 3 tasks         |
|                                  | running", "Chain: 1 task waits for you, 1    |
|                                  | may need a look, 2 running". The first line  |
|                                  | says the same: "1 task waits for you. It may |
|                                  | not go on until you see to it. The others go |
|                                  | on.", the last only where every other one is |
|                                  | running or reopening. Nobody waits: "No task |
|                                  | asks you anything. 1 task may need a look:   |
|                                  | it may have stopped." Going on: "The chain   |
|                                  | follows 3 tasks, each until its session      |
|                                  | ends.", then each reason a window is gone,   |
|                                  | once, after the titles it holds for.         |
|                                  | One task reads as above                      |
+----------------------------------+----------------------------------------------+
| Chain screen, the control        | Resume chain… in Pause chain…'s place once   |
|                                  | the job's three tries are spent, and only    |
|                                  | then (``renew``). Its sheet: "Reopen the     |
|                                  | window of <entry>?", "The chain tries three  |
|                                  | times more to reopen it, on its own          |
|                                  | conversation. Nothing that failed is         |
|                                  | retried." For two jobs: "Reopen the windows  |
|                                  | of <entry>, <entry>?" and "to reopen each of |
|                                  | them". It runs invariant oracle chain        |
|                                  | resume <project>.                            |
|                                  | For every other reason Pause chain… stays:   |
|                                  | resuming would open nothing, so the page     |
|                                  | does not offer it                            |
+----------------------------------+----------------------------------------------+
| Paused with its window gone      | The paused words as today, then "Its Claude  |
|                                  | window closed before the work was done. It   |
|                                  | is reopened once you resume the chain."      |
+----------------------------------+----------------------------------------------+
| Technical details                | One line: since when the window is gone, the |
|                                  | ledger's own word for why, the tries made    |
|                                  | and when the next one is                     |
+----------------------------------+----------------------------------------------+

Owed on a phone: a stuck job's card and Chain screen, Resume chain… from it,
and an idle chain's lines, a limit's among them.

As built for ADR-027 ruling 25 and ADR-038 ruling 14: a loop on the queue
-------------------------------------------------------------------------

A loop of waits on a project's queue (BUG_194, BUG_195) holds every entry
in it for good, and since ADR-038 ruling 14 one above the would-be start
holds the chain for the user (:need:`DEC_ADR_027_D81`,
:need:`DEC_ADR_038_D13`). Built from the approved redesign of record
(ADR-043 ruling 9, :need:`DEC_ADR_043_D10`), whose Needs-you chain card is
"as today": the loop's card is that card, as the stuck session's is drawn,
folded past three in a project as a project's proposals fold (ADR-043
ruling 6, :need:`DEC_ADR_043_D9`, guideline 4); the Chain screen gains one
status, chip and sentence of its existing kind; a queue row's line gains one
part. No new section, screen or kind of row (guideline 7). Every word below
is ``panel``'s chain set.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs-you chain card             | One per loop on a project's queue, for its   |
|                                  | first three loops (the one that holds the    |
|                                  | chain first, then the queue's order): kicker |
|                                  | the project's name, title "A loop holds      |
|                                  | <entries>", the needs chip "Loop", and the   |
|                                  | note "<loop words>. None of them can start   |
|                                  | until one wait in it is dropped" with, when  |
|                                  | it holds the chain, "; nothing below it      |
|                                  | starts on its own", then "On the Mac, run:   |
|                                  | <the queue wait-on that drops the suggested  |
|                                  | wait>." No button: the fix is a queue edit   |
|                                  | the user chooses. Ranked first, with a       |
|                                  | stuck session; it opens the project's Chain  |
|                                  | screen                                       |
+----------------------------------+----------------------------------------------+
| Needs-you chain card, folded     | Past three loops in a project, the rest are  |
|                                  | one counted card after the three: title      |
|                                  | "<n> more loops hold queued work" ("1 more   |
|                                  | loop holds queued work"), the chip "Loop",   |
|                                  | the note "None of their entries can start    |
|                                  | until one wait in each loop is dropped. The  |
|                                  | Chain screen names each loop and the wait to |
|                                  | drop." No button; it opens the project's     |
|                                  | Chain screen                                 |
+----------------------------------+----------------------------------------------+
| Queue row, secondary line        | "In a loop: <loop words>" on each entry in   |
|                                  | one, after "Waits on <ids>"                  |
+----------------------------------+----------------------------------------------+
| Projects row, the chain line     | "Chain: held by a loop" while a loop holds   |
|                                  | the chain and nothing runs; " · a loop holds |
|                                  | it" after any other status while one does    |
+----------------------------------+----------------------------------------------+
| Chain screen, status             | While a loop holds the chain and no start    |
|                                  | runs or opens and the chain is not paused:   |
|                                  | the status "held by a loop", its chip "Held  |
|                                  | by a loop" (needs tone), ahead of the weekly |
|                                  | usage's "Held". Its first line says what is  |
|                                  | asked and what doing nothing means: "A loop  |
|                                  | holds <entry>, <ref>: <loop words>. Until    |
|                                  | one wait in it is dropped, nothing in        |
|                                  | <project>'s queue starts on its own. To drop |
|                                  | <entry>'s wait on <dependency>, run on the   |
|                                  | Mac: <command>." Under any other status the  |
|                                  | same sentence follows the status sentence    |
+----------------------------------+----------------------------------------------+
| Chain screen, Technical details  | One line per loop on the queue: "<loop       |
|                                  | words>: drop <entry>'s wait on <dependency>  |
|                                  | (<command>)"                                 |
+----------------------------------+----------------------------------------------+
| Chain screen, Start              | Offered on what ``oracle chain start``       |
|                                  | would take: never below an entry a loop      |
|                                  | holds; for an entry that waits only on lower |
|                                  | entries, its first runnable dependency       |
+----------------------------------+----------------------------------------------+
| The chain read                   | ``loops``, ``hold`` and each entry's         |
|                                  | ``loop``, ``held`` and ``needs`` are judged  |
|                                  | under the project's own ``oracle.chain``     |
|                                  | settings (``chain.read_settings``, read      |
|                                  | again once a minute while an entry waits),   |
|                                  | as the hand-over judges them; ``status`` is  |
|                                  | ``loop_held`` as the screen row above says   |
+----------------------------------+----------------------------------------------+

As built for ADR-031 increment 4: a window that ends itself
-----------------------------------------------------------

A chained session's final landing now ends its own window, and a landed
window the user keeps no longer holds the chain (ADR-031 rulings 1 and 2).
The phone's words for it (:need:`DEC_ADR_031_D13`, readings in
:need:`DEC_ADR_031_I4`), from the panel's existing components with no mockup
round (ADR-027 ruling 16): no new screen, component or action, and
``oracle/webpage`` is unchanged. Every word below is ``panel``'s chain set.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| The chain read                   | Each project's chain gains ``kept`` (how     |
|                                  | many windows the ledger's ``kept`` lists),   |
|                                  | ``chained_today`` (the ledger's starts on    |
|                                  | the local day, the daily cap's number;       |
|                                  | ``null`` when the ledger cannot be read) and |
|                                  | ``sessions_today`` (every session started    |
|                                  | in the project that day, counted by the      |
|                                  | CLI's injected ``sessions`` reader, read     |
|                                  | again once a minute; ``null`` without a      |
|                                  | reader or a count). ``landed.state`` carries |
|                                  | ``ending`` and ``ongoing``; ``landed``       |
|                                  | gains ``outcome``, the landing record's      |
|                                  | outcome                                      |
+----------------------------------+----------------------------------------------+
| Now card, the step's line        | "Landed · ending its own window" while       |
|                                  | ``ending``; "Landed · work is still running  |
|                                  | in its window; the chain waits until it      |
|                                  | finishes" while ``ongoing``. Neither has a   |
|                                  | button. Shown only while the chain follows   |
|                                  | no start                                     |
+----------------------------------+----------------------------------------------+
| Not shown on Now                 | A window that ended itself (its closer       |
|                                  | recorded ``ended``, or the step ended the    |
|                                  | landing ``ended_itself``), and a window the  |
|                                  | user keeps (``kept``, and a landed record an |
|                                  | earlier build left in ``users`` or           |
|                                  | ``left_open``, which the step moves to       |
|                                  | ``kept`` on its next tick)                   |
+----------------------------------+----------------------------------------------+
| The project's chain line         | After the queued and proposed counts, " · 1  |
|                                  | window kept open" or " · N windows kept      |
|                                  | open", when any is kept: "Chain: waiting · 2 |
|                                  | queued · 1 window kept open"                 |
+----------------------------------+----------------------------------------------+
| The Window open card             | Fallback only. Its note is the why, then     |
|                                  | "Close ends it; Leave open keeps it, and the |
|                                  | chain goes on beside it." Its whys are       |
|                                  | unchanged; "It landed, and its window still  |
|                                  | holds the project." is gone                  |
+----------------------------------+----------------------------------------------+
| The Leave open sheet             | "Keeps the window where <ref> landed open.   |
|                                  | The oracle does not ask it again. The chain  |
|                                  | goes on beside it."                          |
+----------------------------------+----------------------------------------------+
| What is going on                 | Last, on a chain whose ledger was read: "N   |
|                                  | started today (M chained)."; with the        |
|                                  | sessions not counted, "M chained started     |
|                                  | today; the others cannot be counted."        |
+----------------------------------+----------------------------------------------+

As built for BUG_089: the oracle out of date
--------------------------------------------

When the document's ``oracle.skew`` is set, the oracle running the page is
older than the invariant installed under it (:doc:`oracle.md </architecture/oracle>`, "An older
oracle"). ``panel.view`` then puts one card first under Problems, with the row
key ``oracle|build``, which no project row can have, and a detail under the same
key; the page draws both with the components it has, so the script is
unchanged.

+-------------------+--------------------------------------------------+
| Element           | Rule                                             |
+===================+==================================================+
| The card          | Kicker "Session Oracle", title "The oracle is    |
|                   | out of date", one problem chip ("Restarting"     |
|                   | when the installed tree changed, so the oracle   |
|                   | restarts itself; "Restart needed" when only a    |
|                   | rule gap shows it), the note "Not read:          |
|                   | ``<names>``" when it left projects unread, no    |
|                   | button, not a tap card                           |
+-------------------+--------------------------------------------------+
| The count         | It counts once on the Problems tile and in the   |
|                   | document title, however many projects it left    |
|                   | unread                                           |
+-------------------+--------------------------------------------------+
| No project blamed | A project left unread has no card at all: never  |
|                   | "Cannot read this project" for the oracle's own  |
|                   | age                                              |
+-------------------+--------------------------------------------------+
| The detail        | "What is going on" says what happened and        |
|                   | whether it restarts itself, then which projects  |
|                   | it cannot read until then; no step; "Technical   |
|                   | details" carries both stamps, the rule ids this  |
|                   | build lacks, each unread project's load error,   |
|                   | and the commands that restart it by hand         |
+-------------------+--------------------------------------------------+

As built for ADR-029 increment 1: a window's last message
---------------------------------------------------------

IDEA_029's Read half (:need:`DEC_ADR_009_D17`, :need:`DEC_ADR_029_D11`). A
live Claude window's last message is drawn on its card, its row on the
Leftovers screen and its detail, from this page's tokens and components with
no new screen. The server side is :doc:`oracle.md </architecture/oracle>`,
"Shipped: a window's last message".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Full card (Needs you, Problems)  | Under the chips and before the note, an      |
|                                  | inset block (``surface-inset``, radius 14,   |
|                                  | padding 12 × 14, 4 px gap) holding the label |
|                                  | "Claude" (13 px semibold ``text-tertiary``)  |
|                                  | over Claude's last text in 15 px             |
|                                  | ``text-secondary``, at most three lines, cut |
|                                  | with an ellipsis (``-webkit-line-clamp:      |
|                                  | 3``). The card carries at most the text's    |
|                                  | first 600 characters                         |
+----------------------------------+----------------------------------------------+
| Compact card (Working, Idle)     | One line of the text under its phase line,   |
|                                  | 13 px ``text-tertiary``, cut with an         |
|                                  | ellipsis                                     |
+----------------------------------+----------------------------------------------+
| Leftovers, a window's row        | The compact card's one line, under the row's |
|                                  | state line (:need:`DEC_ADR_029_D18`): the    |
|                                  | person reads it to decide on Close…          |
+----------------------------------+----------------------------------------------+
| Session detail, **Last message** | A section after "What is going on": its      |
|                                  | section label, then the prompt Claude's text |
|                                  | answers under "You" when the read has it,    |
|                                  | then the text under "Claude", each in its    |
|                                  | own inset block. Past 1200 characters the    |
|                                  | text shows its first 1200 and an ellipsis,   |
|                                  | and a "Show all" link button (44 px) opens   |
|                                  | the rest in place; it stays open across      |
|                                  | refreshes until the person leaves the        |
|                                  | detail. "Open conversation" ends it since    |
|                                  | increment 2 (below)                          |
+----------------------------------+----------------------------------------------+
| Text                             | The session's own, set with ``textContent``, |
|                                  | never markup: a ``<script>`` or a markdown   |
|                                  | link shows as its characters. Its line       |
|                                  | breaks are kept (``pre-wrap``), and a word   |
|                                  | too long for the line breaks rather than     |
|                                  | pushing the screen sideways, unlike the      |
|                                  | panel's own words. It is not a label, so it  |
|                                  | is outside the wording table (ADR-029 D11)   |
+----------------------------------+----------------------------------------------+
| None                             | A row with no text from Claude, a gone       |
|                                  | window, or a read that stopped at a shape    |
|                                  | the host does not know draws no block and no |
|                                  | placeholder                                  |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Claude", "You", "Last message" and "Show
all". The page drops the text after 60 seconds in the background, as built
with increment 2 (below).

As built for ADR-029 increment 2: the Conversation
--------------------------------------------------

Screen 9's reading parts (:need:`DEC_ADR_029_D11`, :need:`DEC_ADR_009_D17`),
from this page's tokens and components; the composer, Stop, the answers and a
send's states are increments 3 to 6 and are not drawn. The server side is
:doc:`oracle.md </architecture/oracle>`, "Shipped: a window's conversation".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Session detail, **Open           | A 48 px secondary button, full width, ending |
| conversation**                   | the Last message section; with no last       |
|                                  | message it stands alone in the same place.   |
|                                  | Drawn when the server reads conversations    |
|                                  | and the row has a live window                |
|                                  | (:need:`DEC_ADR_029_D23`). A leftover        |
|                                  | window's row has no detail, so no way in     |
+----------------------------------+----------------------------------------------+
| 1 · Top                          | The freshness line (the page's own, as on    |
|                                  | every screen), then the back link "‹         |
|                                  | ``<title>``", 44 px, back to the detail      |
+----------------------------------+----------------------------------------------+
| 2 · Head                         | The kicker "``<project>`` · Conversation"    |
|                                  | (uppercase), the title (22 px bold), the     |
|                                  | state chips with their ages, as the detail's |
+----------------------------------+----------------------------------------------+
| 3 · The turns                    | Oldest first, newest at the bottom, 12 px    |
|                                  | apart. The person's turn a quiet card        |
|                                  | (``surface-quiet``, ``border``) under "You", |
|                                  | Claude's a card (``surface-card``) under     |
|                                  | "Claude", each label 13 px semibold          |
|                                  | ``text-tertiary`` over the text in 15 px,    |
|                                  | line breaks kept, a long word broken. A tool |
|                                  | call is one line of 13 px monospace in       |
|                                  | ``text-tertiary``, no card, in a single-line |
|                                  | scroller ("Ran git status"). A text cut at   |
|                                  | the cap ends with "Cut here: the rest is on  |
|                                  | the Mac" (13 px ``text-tertiary``). A live   |
|                                  | window with no turns yet shows none, and no  |
|                                  | placeholder                                  |
+----------------------------------+----------------------------------------------+
| Bottom and "New messages"        | It opens scrolled to the bottom and stays    |
|                                  | there as turns arrive while the view is      |
|                                  | within 48 px of it. Scrolled up, a changed   |
|                                  | read leaves the scroll alone and floats the  |
|                                  | pill "New messages" at the foot (44 px,      |
|                                  | radius 22, ``surface-button``, 15 px         |
|                                  | semibold in ``link``, 24 px above the bottom |
|                                  | safe area): a tap scrolls down and puts it   |
|                                  | away, as scrolling to the bottom does        |
+----------------------------------+----------------------------------------------+
| Refresh                          | Asked when the screen opens and 2 s after    |
|                                  | each answer, with the last cursor, only      |
|                                  | while it is open and the page visible; at    |
|                                  | once when the page is seen again. An         |
|                                  | unchanged read redraws nothing new; a failed |
|                                  | one keeps what is shown and waits twice as   |
|                                  | long each time, up to 60 s                   |
|                                  | (:need:`DEC_ADR_029_D24`)                    |
+----------------------------------+----------------------------------------------+
| Off: cannot read                 | A quiet card, "Can't read this session here  |
|                                  | — use the Mac.", at the top of the turns, in |
|                                  | place of anything older; the newer turns     |
|                                  | stand under it (:need:`DEC_ADR_029_D22`)     |
+----------------------------------+----------------------------------------------+
| Off: gone                        | A quiet card, "The Claude window is gone.",  |
|                                  | in place of the turns                        |
+----------------------------------+----------------------------------------------+
| In the background                | Hidden for 60 s, the page clears every       |
|                                  | session text it holds, the overview's        |
|                                  | excerpts with the conversation, from the     |
|                                  | screen and from memory; coming back shows    |
|                                  | "Reading again…" (14 px ``text-secondary``)  |
|                                  | until the next read                          |
+----------------------------------+----------------------------------------------+
| Text                             | Set with ``textContent``, never markup, as   |
|                                  | for the excerpt                              |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Open conversation", "Conversation", "New
messages", "Cut here: the rest is on the Mac", "Reading again…", "Can't read
this session here — use the Mac." and "The Claude window is gone.".

As built for ADR-029 increment 3: sending
-----------------------------------------

Screen 9's composer and a send's states, and the waiting card's "Reply…"
(:need:`DEC_ADR_029_D2`, :need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D30`,
:need:`DEC_ADR_029_D31`), from this page's tokens and components; Stop, the
answers and the confirm sheet for a permission are increments 4 to 6 and are
not drawn. The server side is :doc:`oracle.md </architecture/oracle>`,
"Shipped: sending to a window".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs you card waiting for       | A primary button, "Reply…", before Details,  |
| input, **Reply…**                | where the page sends and the row has a live  |
|                                  | window it reads; it opens the Conversation   |
|                                  | with the composer focused. A card waiting on |
|                                  | a question or a permission keeps ADR-009     |
|                                  | D8's card ("Answer…" is increment 5's)       |
+----------------------------------+----------------------------------------------+
| 5 · The composer                 | Fixed above the bottom safe area on          |
|                                  | ``surface-sheet`` (radius 18 at the top),    |
|                                  | outside the screen the 2-second read         |
|                                  | redraws, so the draft is never taken: a text |
|                                  | area (16 px, radius 22, ``surface-inset``,   |
|                                  | 44 px tall, growing to five lines) and a 44  |
|                                  | px round primary Send button (an up arrow,   |
|                                  | labelled "Send"). Its placeholder is         |
|                                  | "Message Claude", or "Message Claude — sent  |
|                                  | when this turn ends" while a turn runs. The  |
|                                  | turns keep 96 px clear above it, and "New    |
|                                  | messages" floats above it                    |
+----------------------------------+----------------------------------------------+
| A refusal at the tap             | "Not sent: ``<reason>``", 13 px in           |
|                                  | ``accent-problem`` above the text area; the  |
|                                  | text stays in it                             |
+----------------------------------+----------------------------------------------+
| A send                           | After the turns, a "You" quiet card with the |
|                                  | text the page holds and its state line under |
|                                  | it: 13 px, ``text-secondary``, ``working``   |
|                                  | or ``problem`` by its tone, and its one      |
|                                  | action as a link button with a 44 px hit     |
|                                  | area after a "·": Undo while held, Cancel    |
|                                  | while queued. Undo gives the text back to an |
|                                  | empty composer. The wait for quiet and the   |
|                                  | typing read "Sending…" with no action. A     |
|                                  | delivered send shows its line alone, as its  |
|                                  | turn arrives above                           |
+----------------------------------+----------------------------------------------+
| Off                              | In the composer's place, 14 px               |
|                                  | ``text-secondary`` under the turns: "Send    |
|                                  | from here works for Terminal windows only."  |
|                                  | or "Claude is not running in this window."   |
|                                  | A session the page cannot read, or a gone    |
|                                  | window, shows its card (increment 2) and no  |
|                                  | composer                                     |
+----------------------------------+----------------------------------------------+
| Restarted                        | A send of this page the server under a new   |
|                                  | boot does not list reads "Dropped, not       |
|                                  | delivered: the oracle restarted"             |
+----------------------------------+----------------------------------------------+
| In the background                | After 60 s hidden the sends' texts go with   |
|                                  | every other session text; their lines stay.  |
|                                  | The draft stays in the composer              |
+----------------------------------+----------------------------------------------+

A send's lines are the state table below (screen 9), with "Not sent:" worded
by its reason ("The session changed since you looked." followed by what
changed: "A new turn began.", "Claude restarted in it.", "It moved to another
terminal.", "It is another Claude window now."). The labels join
``panel.WORDS``: "Reply…", "Message Claude", "Message Claude — sent when
this turn ends", "Send", "Undo", each state's line, each reason, and the
alert's "A message from the phone was not confirmed".

As built for ADR-029 increment 4: Stop and slash commands
---------------------------------------------------------

Screen 9's Stop (:need:`DEC_ADR_029_D35`, :need:`DEC_ADR_029_D36`) and slash
commands sent from the composer (:need:`DEC_ADR_029_D37` to D39), from this
page's tokens and components. The answers and the confirm sheet for a
permission are increments 5 and 6. The server side is :doc:`oracle.md
</architecture/oracle>`, "Shipped: stopping a turn and slash commands".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| 5 · Stop                         | A 44 px round secondary button               |
|                                  | (``surface-button``, a filled square icon in |
|                                  | ``text``, labelled "Stop") in the composer   |
|                                  | row between the text area and Send, while    |
|                                  | the server offers it: a turn runs in a       |
|                                  | Terminal tab where Claude runs, with no      |
|                                  | question or permission prompt open           |
+----------------------------------+----------------------------------------------+
| Stop alone                       | Where send is off and Stop is offered (a     |
|                                  | session the page cannot read, ruling 11),    |
|                                  | the composer shows Stop alone, with no text  |
|                                  | area and no Send                             |
+----------------------------------+----------------------------------------------+
| A tap                            | One tap, no sheet; the draft in the text     |
|                                  | area stays as it is. The stop shows after    |
|                                  | the turns as a "You" quiet card reading      |
|                                  | "Stop" with a send's state line: "Sending… · |
|                                  | Undo" for 5 s, then "Sent · checking",       |
|                                  | "Delivered" (its line alone) or "Not         |
|                                  | confirmed — check the session on the Mac".   |
|                                  | Undo removes it and leaves the draft alone   |
+----------------------------------+----------------------------------------------+
| Refused                          | "Not sent: ``<reason>``" as for a send, at   |
|                                  | the tap above the text area, or on the       |
|                                  | stop's card: "Claude's turn had already      |
|                                  | ended.", "Claude is waiting on a prompt —    |
|                                  | answer it on the Mac.", "Someone is typing   |
|                                  | on the Mac.", "The session changed since you |
|                                  | looked." with what changed                   |
+----------------------------------+----------------------------------------------+
| After it                         | The turns show Claude Code's own "[Request   |
|                                  | interrupted by user]" as the person's turn,  |
|                                  | as written in the transcript                 |
+----------------------------------+----------------------------------------------+
| A slash command                  | Typed in the composer and sent as a message: |
|                                  | the same card, Undo and state lines. A       |
|                                  | command that opens a menu when given no      |
|                                  | arguments is refused at the tap, "Not sent:  |
|                                  | This command opens a menu — use it on the    |
|                                  | Mac.", and stays in the text area            |
+----------------------------------+----------------------------------------------+
| A command in the turns           | A command, from the phone or the Mac, shows  |
|                                  | as the person's turn, ``/name args``; its    |
|                                  | output is not shown                          |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Stop", "Claude's turn had already ended.",
"Claude is waiting on a prompt — answer it on the Mac." and "This command
opens a menu — use it on the Mac."; "Slash commands are sent from the Mac for
now." is gone.

As built for ADR-029 increment 5: answering a question
------------------------------------------------------

Screen 9's question block and the waiting card's "Answer…"
(:need:`DEC_ADR_029_D8`, :need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D45`,
:need:`DEC_ADR_029_D46`), from this page's tokens and components. A
permission prompt's block and its confirm sheet are increment 6. The server
side is :doc:`oracle.md </architecture/oracle>`, "Shipped: answering a
question".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs you card waiting on a      | A primary button, "Answer…", before Details, |
| question, **Answer…**            | where the page answers, the row has a live   |
|                                  | window and the server read its question; it  |
|                                  | opens the Conversation at the question. The  |
|                                  | card's note is the question's first line     |
|                                  | (the session's text, at most 200 characters, |
|                                  | set as text). A question that cannot be read |
|                                  | keeps ADR-009 D8's card, its note "Can't     |
|                                  | read this prompt here — use the Mac."        |
+----------------------------------+----------------------------------------------+
| 4 · What Claude is waiting on    | After the turns and the sends, a card on     |
|                                  | ``tile-needs`` (16 px between questions):    |
|                                  | each question's text in 17 px semibold, then |
|                                  | one 48 px secondary button per choice, full  |
|                                  | width, its label over its description (13 px |
|                                  | ``text-secondary``) when it has one          |
+----------------------------------+----------------------------------------------+
| A lone single-select question    | A tap on a choice sends it at once (one tap, |
|                                  | Undo). "Other…", a 48 px secondary button,   |
|                                  | opens a one-line 16 px field and a 48 px     |
|                                  | primary "Send"                               |
+----------------------------------+----------------------------------------------+
| Several questions, or a          | Each choice is a toggle (``aria-pressed``,   |
| multi-select                     | ``accent-primary`` when on): one per         |
|                                  | single-select question, any number for a     |
|                                  | multi-select. "Other…" opens the question's  |
|                                  | field. One 48 px primary "Send answer" ends  |
|                                  | the block, enabled once every question has   |
|                                  | an answer, and sends them together           |
+----------------------------------+----------------------------------------------+
| While it is chosen               | The block keeps the choices and the "Other"  |
|                                  | text across the 2-second reads; a read waits |
|                                  | while the person types in "Other". A new     |
|                                  | question starts afresh                       |
+----------------------------------+----------------------------------------------+
| A send                           | The block goes, and the answer shows as a    |
|                                  | "You" quiet card with the chosen labels (one |
|                                  | line per question) and a send's state line,  |
|                                  | as a message's; Undo brings the block back   |
|                                  | as it was                                    |
+----------------------------------+----------------------------------------------+
| Refused                          | "Not sent: ``<reason>``", 13 px in           |
|                                  | ``accent-problem`` at the foot of the block, |
|                                  | or on the answer's card: "Claude is no       |
|                                  | longer waiting on that question.", "Someone  |
|                                  | is typing on the Mac.", "The session changed |
|                                  | since you looked." with what changed         |
+----------------------------------+----------------------------------------------+
| Off: cannot read                 | A quiet card, "Can't read this question here |
|                                  | — use the Mac.", in the block's place        |
+----------------------------------+----------------------------------------------+
| Text                             | Every question, label, description and       |
|                                  | "Other" set with ``textContent``, never      |
|                                  | markup. "Chat about this" is not offered     |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Answer…", "Send answer", "Other…", "Your
answer", "Can't read this question here — use the Mac.", "Can't read this
prompt here — use the Mac.", "Claude is no longer waiting on that question."
and "That answer does not fit the question."; the waiting sentences are
those of "States" above.

As built for ADR-029 increment 6: answering a permission prompt
----------------------------------------------------------------

Screen 9's permission block, the sheet "Confirm a permission answer", screen
10 · Phone rules and the waiting card's "Answer…" on a permission prompt
(:need:`DEC_ADR_029_D9`, :need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D48`,
:need:`DEC_ADR_029_D50`, :need:`DEC_ADR_029_D54`, :need:`DEC_ADR_029_D55`),
from this page's tokens and components. The server side is :doc:`oracle.md
</architecture/oracle>`, "Shipped: answering a permission prompt".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs you card waiting on a      | A primary button, "Answer…", before Details, |
| permission, **Answer…**          | where the page answers, the row has a live   |
|                                  | window and the server read its prompt; it    |
|                                  | opens the Conversation at the prompt. The    |
|                                  | card's note is the first line of what the    |
|                                  | prompt asks (the session's text, at most 200 |
|                                  | characters, set as text). A prompt that      |
|                                  | cannot be read keeps ADR-009 D8's card, its  |
|                                  | note "Can't read this prompt here — use the  |
|                                  | Mac."                                        |
+----------------------------------+----------------------------------------------+
| 4 · What Claude is waiting on    | After the turns and the sends, a card on     |
|                                  | ``tile-needs``: "Claude asks to use          |
|                                  | ``<tool>``" in 17 px semibold, what it asks  |
|                                  | in a 13 px monospace inset scroller, then    |
|                                  | one 48 px secondary button per choice, full  |
|                                  | width, in the prompt's order, its words as   |
|                                  | the prompt has them. A tap opens the sheet   |
+----------------------------------+----------------------------------------------+
| The sheet                        | Screen 3's bottom sheet: the title by the    |
|                                  | choice's kind ("Allow Claude to run this     |
|                                  | once?", "Always allow this?", "Allow this    |
|                                  | for this session?", "Deny this?"), "In       |
|                                  | ``<project>`` › ``<title>``.", an inset with |
|                                  | the tool and what it asks in monospace, an   |
|                                  | inset **Your choice** with the choice's      |
|                                  | words, and for an always an inset **Adds     |
|                                  | this rule** (the rule in monospace, "Kept in |
|                                  | this project's Claude settings. Listed under |
|                                  | Phone rules, where you can remove it."), for |
|                                  | a session choice "Lasts until this Claude    |
|                                  | window ends. Nothing is saved." The deed     |
|                                  | ("Allow once", "Always allow", "Allow for    |
|                                  | this session" primary, "Deny" secondary)     |
|                                  | over Cancel, which holds focus, and the      |
|                                  | expiry line. No Copy                         |
+----------------------------------+----------------------------------------------+
| A send                           | The block goes, and the answer shows as a    |
|                                  | "You" quiet card with the choice's words and |
|                                  | a send's state line, as a message's, with no |
|                                  | Undo and no Cancel                           |
+----------------------------------+----------------------------------------------+
| Refused                          | On the sheet, or on the answer's card: "Not  |
|                                  | sent: ``<reason>``": "Claude is no longer    |
|                                  | waiting on that prompt.", "Someone is typing |
|                                  | on the Mac.", "The session changed since you |
|                                  | looked." with what changed                   |
+----------------------------------+----------------------------------------------+
| Off: cannot read                 | A quiet card, "Can't read this prompt here — |
|                                  | use the Mac.", in the block's place          |
+----------------------------------+----------------------------------------------+
| Overview, **Phone rules**        | A 64 px list row in its own section after    |
|                                  | Notifications, "Phone rules" over "N rules   |
|                                  | added from phones", with a chevron; no row   |
|                                  | while there are none                         |
+----------------------------------+----------------------------------------------+
| 10 · Phone rules                 | The back link "‹ Sessions", the title "Phone |
|                                  | rules", "Every 'always allow' given from a   |
|                                  | phone. Rules added at the Mac are not listed |
|                                  | here.", then one 64 px row per rule: the     |
|                                  | rule in 15 px monospace (a scroller) over    |
|                                  | "``<project>`` · from ``<device>`` ·         |
|                                  | ``<date>``", with a "Remove…" pill           |
+----------------------------------+----------------------------------------------+
| Remove…                          | Screen 4's destructive sheet: "Remove this   |
|                                  | rule?", **This deletes** "The rule           |
|                                  | ``<rule>`` from ``<project>``'s Claude       |
|                                  | settings", Cancel first and focused, then    |
|                                  | "Remove rule". Its result says "Removed." or |
|                                  | "It was already gone from the Mac's          |
|                                  | settings." and the row goes; a failure says  |
|                                  | why and the row stays                        |
+----------------------------------+----------------------------------------------+
| Text                             | What the prompt asks, each choice's words    |
|                                  | and each rule set with ``textContent``,      |
|                                  | never markup                                 |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Claude asks to use {tool}", "Allow Claude
to run this once?", "Always allow this?", "Allow this for this session?",
"Deny this?", "Your choice", "Adds this rule", the two notes above, "Allow
once", "Always allow", "Allow for this session", "Deny", "Phone rules", "N
rules added from phones", the screen's intro, "Remove…", "Remove this
rule?", "Remove rule", the removal's results, "Claude is no longer waiting
on that prompt.", "The Mac could not read this project's Claude settings.",
and the three reasons an always is not confirmed (no rule appeared, several
did, one of another tool did); the waiting sentence for a permission is the
design's, "Claude asked for permission N min ago. Answer it here or on the
Mac." (States above).

Talking to sessions: the design of record (ADR-029)
---------------------------------------------------

**Built, increments 1 to 7.** ADR-029 (IDEA_060) is accepted (2026-11-20);
the screens below are all built (the "As built" sections above say how), and
its increment 7, ``doctor``'s ``oracle talk`` row (:need:`DEC_ADR_029_D59`),
is built and draws nothing on the page: a session the page cannot read
already shows the cannot-read card here, and ``doctor`` names the shape and
its Claude Code version on the Mac. The
screens are built from this page's tokens and components, with no mockup
round, as ADR-027 ruling 16 did for the chain, and the user reviewed them
with the plan (:need:`DEC_ADR_029_D13`). The server side is :doc:`oracle.md
</architecture/oracle>`, from "Shipped: a window's last message" to
"Shipped: answering a permission prompt". "Inc" below is ADR-029's
increment.

.. mermaid::

   stateDiagram-v2
       Overview --> Detail: tap a card
       Overview --> Conversation: Reply… (inc 3, built), Answer… on a question (inc 5, built) or on a permission (inc 6, built)
       Detail --> Conversation: Open conversation (inc 2, built)
       Conversation --> Conversation: Send and Undo (inc 3, built), Stop (inc 4, built), a question's answer (inc 5, built)
       Conversation --> Confirm: a permission choice (inc 6, built)
       Confirm --> Conversation: Allow or Deny, or Cancel
       Conversation --> Detail: back
       Overview --> PhoneRules: Phone rules row (inc 6, built)
       PhoneRules --> Destructive: Remove…
       Destructive --> PhoneRules: Cancel, or Done after the result
       PhoneRules --> Overview: back

9 · Conversation (inc 2 to 6)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A view inside the page, like the detail, opened from a session's detail or
from a waiting card's "Answer…" or "Reply…". Items 1 to 3, "In the
background" and the cannot-read card are built (increment 2, "As built for
ADR-029 increment 2" above); item 5 without Stop, "Reply…", a send's states
and "Off, and why" are built (increment 3, "As built for ADR-029 increment
3" above); Stop is built (increment 4, "As built for ADR-029 increment 4"
above); a question's block and "Answer…" are built (increment 5, "As built
for ADR-029 increment 5" above); a permission prompt's block is built
(increment 6, "As built for ADR-029 increment 6" above). Top to bottom:

1. The freshness line, then the back link "‹ ``<title>``" to the detail,
   44 px.
2. The kicker "``<project>`` · Conversation" (uppercase), the title (22 px
   bold) and the state chips.
3. **The turns**, oldest first, newest at the bottom, 12 px apart. The
   user's turn is a quiet card (``surface-quiet``) under the label "You";
   Claude's text a card (``surface-card``) under "Claude"; a tool call one
   line of 13 px monospace in ``text-tertiary`` with no card, in a
   single-line scroller ("Ran ``git status``"). A text cut at the cap ends
   with "Cut here: the rest is on the Mac". The screen opens scrolled to
   the bottom and stays there as turns arrive, unless the person scrolled
   up; then a pill, "New messages", floats above the composer and scrolls
   down.
4. **What Claude is waiting on** (inc 5 and 6, built), the
   last block, with the needs tone (``tile-needs`` ground):

   - A question (built, "As built for ADR-029 increment 5" above): its text
     (17 px semibold), then one 48 px secondary button per choice, full
     width. A multi-select shows its choices as toggles and one primary
     "Send answer". "Other…" opens a 16 px text field and "Send". Several
     questions in one prompt are stacked, and one "Send answer" sends them
     together.
   - A permission prompt (built, "As built for ADR-029 increment 6" above):
     "Claude asks to use ``<tool>``", what it asks in a monospace inset block
     (a scroller), and one 48 px button per choice the prompt offers, in its
     order. Each opens the confirm sheet below.

5. **The composer** (inc 3, built), fixed above the bottom safe area on
   ``surface-sheet``: a text area (16 px, so iOS does not zoom; 44 px tall,
   growing to five lines) and a 44 px round primary Send button. While a
   turn runs, a 44 px round secondary Stop button (a filled square icon,
   inc 4, built) stands beside it, and the placeholder reads "Message Claude
   — sent when this turn ends".

**A send's state** (inc 3, built) shows under its own turn in 13 px, with
the link colour for its one action (a 44 px hit area):

+-----------------------+---------------------------------------------+---------+
| State                 | Line                                        | Tone    |
+=======================+=============================================+=========+
| held (5 s)            | Sending… · Undo                             | idle    |
+-----------------------+---------------------------------------------+---------+
| queued                | Queued: sent when Claude's turn ends ·      | working |
|                       | Cancel                                      |         |
+-----------------------+---------------------------------------------+---------+
| typed, waiting for    | Sent · checking                             | idle    |
| the receipt           |                                             |         |
+-----------------------+---------------------------------------------+---------+
| delivered             | Delivered                                   | idle    |
+-----------------------+---------------------------------------------+---------+
| not confirmed         | Not confirmed — check the session on the    | problem |
|                       | Mac                                         |         |
+-----------------------+---------------------------------------------+---------+
| refused               | Not sent: ``<one plain reason>``            | problem |
+-----------------------+---------------------------------------------+---------+
| dropped               | Dropped, not delivered (the oracle          | problem |
|                       | restarted, or too many were queued)         |         |
+-----------------------+---------------------------------------------+---------+

A held or queued send keeps its text on the page, in memory only, until it
is delivered or gone; a reload forgets it (ADR-009 D17).

**Off, and why** (inc 3, built). Each in place of what it turns off:

- A session the host layer cannot read: one quiet card, "Can't read this
  session here — use the Mac." No composer and no answers; Stop stays while
  a turn runs.
- A window with no Terminal tab (Remote Control, an editor, another
  terminal): the composer is replaced by "Send from here works for Terminal
  windows only." The turns still show.
- A tab where only a shell runs: "Claude is not running in this window."
- **In the background.** Once the page has been hidden for 60 seconds the
  turns are cleared from the screen and from memory; coming back shows
  "Reading again…" until the next read.

Confirm a permission answer (inc 6, built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Screen 3's sheet, over the Conversation:

1. The title, the choice's question: "Allow Claude to run this once?",
   "Always allow this?", "Deny this?", and, for a choice that lasts until the
   window ends (:need:`DEC_ADR_029_D48`), "Allow this for this session?".
   The sentence names the session: "In ``<project>`` › ``<title>``."
2. What it asks: the tool and its input in a monospace inset block.
3. For an allow-always, an inset block **Adds this rule**: the rule as the
   prompt words it in monospace, and "Kept in this project's Claude
   settings. Listed under Phone rules, where you can remove it."
4. The deed button, named for the choice: "Allow once", "Always allow",
   "Allow for this session", "Deny" (primary; Deny secondary), over Cancel,
   which holds focus, and the expiry line. There is no Copy: nothing here
   is a command.

The result returns to the Conversation, where the answer's state shows as a
send's does.

10 · Phone rules (inc 6, built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Reached from a 64 px list row after **Notifications** on the overview,
"Phone rules" over "N rules added from phones" (no row while there are
none):

1. The back link "‹ Sessions", the title "Phone rules", and "Every 'always
   allow' given from a phone. Rules added at the Mac are not listed here."
2. One 64 px row per rule: the rule in 15 px monospace (a scroller) over
   "``<project>`` · from ``<device>`` · ``<date>``", with a "Remove…" pill.
3. "Remove…" opens screen 4's destructive sheet: "Remove this rule?", **This
   deletes** "The rule ``<rule>`` from ``<project>``'s Claude settings",
   Cancel first, then "Remove rule". A rule already gone at the Mac is
   reported as gone, and its row goes.

Words
~~~~~

Every fixed string below is built and in ``panel.WORDS``; each increment's
are listed under its "As built" section above.

+----------------------------------+-----------------------------------+
| Where                            | Text                              |
+==================================+===================================+
| Waiting card button (inc 6,      | Answer… (a permission)            |
| built)                           |                                   |
+----------------------------------+-----------------------------------+
| Waiting sentence, replacing the  | Claude asked for permission N min |
| one before it (inc 6, built)     | ago. Answer it here or on the     |
|                                  | Mac.                              |
+----------------------------------+-----------------------------------+
| Permission block (inc 6, built)  | Claude asks to use ``<tool>``     |
+----------------------------------+-----------------------------------+
| Permission sheet                 | Allow Claude to run this once? ·  |
|                                  | Always allow this? · Allow this   |
|                                  | for this session? · Deny this? ·  |
|                                  | Your choice · Adds this rule ·    |
|                                  | Allow once · Always allow · Allow |
|                                  | for this session · Deny           |
+----------------------------------+-----------------------------------+
| Phone rules                      | Phone rules · N rules added from  |
|                                  | phones · Remove this rule? ·      |
|                                  | Remove rule                       |
+----------------------------------+-----------------------------------+

The redesign of record (ADR-043)
--------------------------------

**Approved 2026-12-09; increments 2 to 6 built** (items 1, 3's signing
request and 5 of "Overview, redrawn", screens 11 and 14, and "As built in
ADR-043 increment 2"; items 2 and 6, screen 12, the Reviews row of "8 ·
Chain, changed", and "As built in ADR-043 increment 3"; screen 13, and "As
built in ADR-043 increment 4"; item 3's proposal,
the Proposed rows of "8 · Chain, changed", and "As built in ADR-043
increment 5", at the end of this section). The user approved a mockup of five
screens (ADR-043 :ref:`ruling 9 <adr-043-ruling-9>`) and accepted the
record (:ref:`ruling 10 <adr-043-ruling-10>`); this section copies
what the build needs from it, and wins where the two disagree. It changes
the overview, moves the Signatures, Notifications and Phone rules blocks to
a Settings screen, and replaces the Recent reviews feed ("As built for
ADR-040 increment 3" above) with a Reviews screen. Every other screen on
this page stays as it is, but for the Chain screen ("8 · Chain, changed"
below). No token and no component is new: the values are those of
"Tokens" and "Components" above. One icon is new, the Settings button's.
Until an increment of ADR-043 builds a part, the sections above describe
what the page serves.

**Modules and arrows.** No module is added, and no arrow the layering
rules forbid is needed. ``oracle/web`` hands ``panel.view`` the signing
read (``SigningPage.view``) as it hands it the chain's and the reviews',
where today it sets ``view.signing`` beside the panel's view; the panel
still imports no ``signing``. The ``Reviews`` port's read grows by why a
landing is named and by each rule's title, which ``ReviewReader`` reads
from ``core/`` and ``domains/`` records. Add to queue… is one more step
``oracle/chainview`` derives, over a new verb of ``invariant queue``. The
panel words what it is handed and reads nothing itself
(:need:`DEC_ADR_043_D4`, :need:`DEC_ADR_043_D6`, :need:`DEC_ADR_043_D8`,
:need:`DEC_ADR_043_D9`). The increment that builds each redraws "Where it
sits" above for what it adds.

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/M4U9hKYow32Decpaeefhrw (boards: today's
page with the live numbers; 1 Overview; 2 A signature; 3 Reviews; 4 One
landing; 5 Settings; flows A to C).

What may appear, and where (:need:`DEC_ADR_043_D1`):

.. mermaid::

   stateDiagram-v2
       [*] --> Sorted: something happens
       Sorted --> NeedsYou: someone waits for the user
       Sorted --> Problems: something is broken
       Sorted --> Information: neither
       NeedsYou --> [*]: the user acts on the card
       Problems --> [*]: the step that fixes it runs
       Information --> Counted: one row, its own screen
       Counted --> Named: an exception (worth a look)
       Counted --> [*]: ages out of its window

The seven guidelines every row and screen is held to are
:need:`DEC_ADR_043_D2`'s; they become rules of the ruleset with ADR-043's
increment 1 (:need:`DEC_ADR_043_D3`).

Overview, redrawn
~~~~~~~~~~~~~~~~~

Top to bottom, the spacing of screen 1:

1. **Header** (built, increment 2). "Sessions" and the freshness line, as
   today. On the right, two 44 px icon buttons: Settings (opens the
   Settings screen; its icon is new, two slider lines with a knob on each,
   20 px, stroke 2), then Refresh. "New session…" is no longer in the
   header (item 5).
2. **Summary strip** (built, increment 3). Four tiles: Need you,
   Problems, Working, Leftovers. No Reviews tile (:need:`DEC_ADR_043_D5`).
3. **Needs you.** Full cards, in this order: signing requests, then the
   rest by severity and age as today.

   - *A signing request* (:need:`DEC_ADR_043_D4`; built, increment 2): the project and the
     request's age; a plain title ("Sign an exception for one session");
     the chip "Waiting for your signature" (needs tone); one note line
     saying what cannot go on without it; a two-button row, "Sign…"
     (primary) and "Decline…" (secondary). The card opens the signature
     screen. Where signing cannot be offered (plain HTTP, a browser
     without passkeys) the card has no "Sign…": its note says why, and
     "Decline…" stays. A request already signed asks nothing more and is
     not drawn or counted here (guideline 1).
   - *A proposal* (:need:`DEC_ADR_043_D9`; built, increment 5): the project and its age; the
     entry's title; the chip "Proposed by a session"; the note "Not on the
     queue. It runs only if you take it."; the card button grid: "Add to
     queue…" (primary), "Start now…", "Dismiss…", Details. A proposal the
     chain's own setting makes says so in its chip and note, and one with
     nothing to press is not a card ("As built in ADR-043 increment 5").
     Past three
     proposals in a project, one list row, "<n> more proposals from
     sessions", with a chevron, opening that project's Chain screen.
   - Every other Needs you card is as today.

4. **Problems, Working, Idle**, as today.
5. **Projects** (the pill built, increment 2), as today, with the header's
   "New session…" now a pill in its section head: it opens the sheet of screen 7 with the first project
   chosen, as the header's button did. A project's row keeps its own pill
   (:need:`DEC_ADR_027_D36`); the mockup does not draw it.
6. **Nothing here needs you** (built, increment 3). A group heading in ``text-secondary`` and a
   quiet list (``surface-quiet``, 1 px ``border``, radius 18) of 64 px
   rows, each a title over one secondary line, with a chevron:

   - "Reviews" over "<n> landings in <days> days · <k> worth a look",
     opening the Reviews screen;
   - "Leftovers" over the leftovers card's line, opening the Leftovers
     screen. The leftovers card is no longer drawn on its own.

The Recent reviews, Signatures, Notifications and Phone rules blocks are
not on the overview.

11 · A signature (built, increment 2)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: A signature
   :id: UI_PANEL_SIGNATURE
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for one open signing request: what it does,
   who asks, what the signature covers, Sign and Decline, and what follows
   each. ``oracle/panel`` words it from ``oracle/signing``'s read and
   ``oracle/webpage`` draws it (:need:`DEC_ADR_043_D4`).

The detail screen's spacing. Top to bottom: the back link "‹ Sessions";
the kicker "Signature · <project>"; the question as the 28 px title ("Sign
an exception for one session?"); the chip "Waiting for your signature ·
<age>"; under it one line saying what is asked and what follows doing
nothing ("The agent that asked is waiting. Nothing is written until you
answer, and the request ends in <time> if you do not.", or "Signed. The
command writes it now." once signed; a design reading made to meet
guideline 6 that board 2 of the mockup does not draw, :need:`DEC_ADR_043_I2`);
a card "What it does", one or two plain sentences; a card "Who
asks, and why", a sentence and the agent's own note as its note line; the
label "What you sign" over an inset block of the signed lines in monospace;
"Sign with your passkey" (primary, 52 px) and "Decline…" (secondary,
52 px), stacked; a quiet card of three sentences beginning "If you sign",
"If you decline" and "If you do neither", the last with the time the
request has left; "Technical details", closed. Decline… opens, under the
buttons, the note field of today's card ("ADR-037 increment 8" above). A
failure is the problem-coloured inset of "As built for ADR-037 increment
1".

12 · Reviews (built, increment 3)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Reviews
   :id: UI_PANEL_REVIEWS
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for what agents judged on landed work: the
   landings worth a look by name, the rest counted by day.
   ``oracle/panel`` words it from the ``Reviews`` port's read and
   ``oracle/webpage`` draws it (:need:`DEC_ADR_043_D5`,
   :need:`DEC_ADR_043_D6`, :need:`DEC_ADR_043_D7`).

Top to bottom: the back link; the kicker "Nothing here needs you"; the
title "Reviews"; the sentence "What the agents judged on work that has
already landed. Nothing here waits for you, and you sign none of it. If a
judgement looks wrong, overturn it and the work reopens." (its middle
sentence, which board 3 does not draw, is the user's ruling of 2026-12-11:
it says nothing is asked, so nothing follows doing nothing); the group **Worth a look · <k>** (heading in
``accent-problem``), one full card per named landing: the project and age,
the landing's title with a chevron, one chip in the problem tone saying why
("Landed with 1 fail", "Landed under your ruling", "You overturned 1
verdict") and one note line; past three, a row "<n> more"; the group **All
clear · <n>**, a list of 64 px rows, "Today", "Yesterday", "Earlier this
week", "Last week", then by week, each over "<n> landings · every one a
pass" and opening to that period's landings as list rows; a quiet card
saying how many counted landings had no rule to judge and how many landed
before the commit was kept, while there are any; a last line, "Landings
are kept here for <days> days." A group with nothing in it is not drawn;
with no landing at all the screen says "No landings in the last <days>
days."

13 · One landing (built, increment 4)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: One landing
   :id: UI_PANEL_LANDING
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for one landing's verdicts: what did not
   pass first, then what passed, each rule by its title, with Overturn… in
   an opened pass. ``oracle/panel`` words it and ``oracle/webpage`` draws
   it (:need:`DEC_ADR_043_D8`).

Top to bottom: the back link "‹ Reviews"; the kicker "<project> · landed
<age> ago"; the landing's title; chips "<k> fail" (problem tone, when any),
"<n> pass" and "<m> not applicable" (idle tone, when any); the line "<n>
rules judged" (board 4 of the mockup adds the commit's short form, which
guideline 5 keeps under Technical details, :need:`DEC_ADR_043_I4`); the line
"Nothing is asked of you here. The work has landed, and nothing changes if
you do nothing." (guideline 6; the board does not draw it); the group **Did
not pass** (heading in ``accent-problem``), one card per standing fail: the
rule's title, the chip "Fail", the judge's note, the cited lines in an inset
block, in ``accent-needs`` the ruling the work landed under where there is
one, and the note "A fail cannot be overturned: it already stands against
the work."; past three, a row "<n> more"; the group **Passed · <n>**, a list
of 56 px rows, the rule's title with "Pass" in ``live`` (or "Not applicable"
in ``text-secondary``) and a chevron; an opened row is a card with the
judge's note, the cited lines, "Judged by <agent>", the label "Disagree? Say
why, for the session" over its field (placeholder "1 to 280 characters"),
and "Overturn…" (secondary, 44 px), which opens the confirm of "As built for
ADR-040 increment 4"; a quiet card, "Overturning files a follow-up with your
note and puts it first on <project>'s queue. Nothing else changes."; "Technical
details", closed: the rule ids, the session's id, the full commit, and
"Not stamped" for a verdict with no stamp. A landing with no kept commit
or no verdicts says so here in :need:`DEC_ADR_043_D7`'s words.

14 · Settings (built, increment 2)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. ui:: Panel screen: Settings
   :id: UI_PANEL_SETTINGS
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for this device's own settings: its passkey,
   its alerts, the phone rules and how long reviews are kept.
   ``oracle/panel`` words it and ``oracle/webpage`` draws it
   (:need:`DEC_ADR_043_D4`).

The back link, the title "Settings", one sentence saying nothing here
waits for the user (guideline 6), then four labelled lists of 64 px
rows: **Signing** (the passkey rows, Register…, and a pending
registration's Approve… or terminal line, each as "As built for ADR-037
increment 1" and "increment 3" have them); **Notifications** (the "Alerts
on this device" row of "As built for ADR-027 increment 4", its line now
ending "never for a review"); **Permissions** (the Phone rules row, opening
screen 10); **Reviews** ("Kept for <days> days", with the key that sets
it).

8 · Chain, changed
~~~~~~~~~~~~~~~~~~

Two blocks of screen 8 change; the rest of it stays. **Proposed**: each
row offers "Add to queue…", "Start now…" and "Dismiss…" in place of its
one "Start…" pill, each under the rule its card's button follows
(:need:`DEC_ADR_043_D9`; built, increment 5). **Recent reviews** gives way to one 64 px list
row, "Reviews", with a chevron, opening the Reviews screen
(:need:`DEC_ADR_043_D5`; built, increment 3).

Words
~~~~~

These join ``panel.WORDS`` as each increment builds its part (increments
2's to 5's are built; "As built in ADR-043 increment 2" to "increment 5"
below list them): "Nothing here
needs you", "Waiting for your signature", "Sign with your
passkey", "What it does", "Who asks, and why", "What you sign", "Sign a
ruling", "Proposed by a session", "Proposed from the queue", "Proposed from
the backlog", "Not on the queue. It runs only if you
take it.", "Add to queue…", "Start now…", "Dismiss…", "{n} more proposals
from sessions", "{n} more proposals", "{n} landings in {days} days", "{k} worth a look", "Worth
a look", "All clear", "Landed with {n} fail", "Landed under your ruling",
"You overturned {n} verdict", "Did not pass", "Passed", "A fail cannot be
overturned: it already stands against the work.", "Disagree? Say why, for
the session", "No rule applied to this change", "Settings". They leave
it: "Recent reviews", "New", "Commit not recorded", "No verdicts
recorded", and those a screen above replaces: "Signatures", the proposal
chip's "Proposed", "Why, for the session". "Sign…" is there already. The
screens above are the list: a string one of them shows and this paragraph
omits joins the table too.

As built in ADR-043 increment 2
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The signing request's card, screen 11 and screen 14
(:need:`DEC_ADR_043_I2`), drawn from this page's tokens and components and
the approved mockup's boards 1, 2 and 5. Where the build decided what the
design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| How the panel gets the request   | ``oracle/web`` hands ``SigningPage.view`` to          |
|                                  | ``panel.view`` as ``signing``; the panel returns it   |
|                                  | worded as ``view.signing`` (each request with its     |
|                                  | screen's words) and places the cards. No arrow is new |
+----------------------------------+-------------------------------------------------------+
| The card's place                 | One per open request not yet signed: first in Needs   |
|                                  | you, ahead of every other card, the oldest request    |
|                                  | first; counted in the Need you tile and the document  |
|                                  | title                                                 |
+----------------------------------+-------------------------------------------------------+
| The kicker                       | The project's name, the last part of the identity the |
|                                  | plan carries, and the request's age; the identity is  |
|                                  | under Technical details                               |
+----------------------------------+-------------------------------------------------------+
| The title and "What it does"     | The panel's table of ruling commands, one entry per   |
|                                  | command that files a request; any other command is    |
|                                  | "Sign a ruling", whose sentence points to the lines   |
|                                  | it shows. The screen's title is the card's title as a |
|                                  | question                                              |
+----------------------------------+-------------------------------------------------------+
| The note line                    | "The agent that asked is waiting. Nothing is written  |
|                                  | until you answer."; over plain HTTP "Signing needs    |
|                                  | the page over HTTPS."; in a browser without passkeys  |
|                                  | "This browser cannot use passkeys."                   |
+----------------------------------+-------------------------------------------------------+
| Signed, not yet written          | No card: nothing is asked of the user any more, so it |
|                                  | is neither placed in Needs you nor counted in the     |
|                                  | tile or the title (guideline 1), and a command that   |
|                                  | dies after the signature leaves nothing behind. It    |
|                                  | stays in ``view.signing``: its screen, when open,     |
|                                  | shows the chip "Signed" (working tone), the line      |
|                                  | "Signed. The command writes it now." and no buttons,  |
|                                  | until the command spends the request                  |
+----------------------------------+-------------------------------------------------------+
| The screen's first line          | Under the chip: "The agent that asked is waiting.     |
|                                  | Nothing is written until you answer, and the request  |
|                                  | ends in <time> if you do not."; once signed, "Signed. |
|                                  | The command writes it now." A design reading made to  |
|                                  | meet guideline 6; board 2 of the mockup does not draw |
|                                  | it                                                    |
+----------------------------------+-------------------------------------------------------+
| Sign…                            | The Signatures card's Sign, unchanged: the challenge  |
|                                  | is in the view, the tap's first deed is               |
|                                  | ``navigator.credentials.get`` (BUG_175). A failure is |
|                                  | the problem inset in the card ("Not signed: …")       |
+----------------------------------+-------------------------------------------------------+
| Decline… on the card             | Opens the screen with the note field already open     |
|                                  | under its buttons; the field, its "Decline" pill and  |
|                                  | the route are ADR-037 increment 8's                   |
+----------------------------------+-------------------------------------------------------+
| Who asks, and why                | "An agent working in <project> asks you to sign this  |
|                                  | as <who>, and waits for your answer.", over the       |
|                                  | reason the plan carries, else the command's question  |
+----------------------------------+-------------------------------------------------------+
| The three sentences              | "If you sign, the command writes what is shown above  |
|                                  | and the agent carries on." · "If you decline, nothing |
|                                  | is written: the command stops and the agent reads     |
|                                  | your note." · "If you do neither, nothing is written, |
|                                  | and the request ends in <time>."                      |
+----------------------------------+-------------------------------------------------------+
| A request that leaves the read   | Its screen goes with it, back to the overview, as a   |
|                                  | gone session's detail does                            |
+----------------------------------+-------------------------------------------------------+
| Over plain HTTP                  | The read lists each open request without its          |
|                                  | challenge, keys or RP id, names no signer and no      |
|                                  | pending registration; ``POST /api/signing/decline``   |
|                                  | is taken there behind the device token and the        |
|                                  | page's own origin; register, sign and approve still   |
|                                  | answer 409                                            |
+----------------------------------+-------------------------------------------------------+
| The Settings button              | A 44 px ``iconbtn`` before Refresh, its icon inline   |
|                                  | SVG, labelled "Settings"; hidden on every screen but  |
|                                  | the overview, as Refresh is                           |
+----------------------------------+-------------------------------------------------------+
| Settings' lists                  | Signing: the passkey row, the name field with         |
|                                  | Register…, each pending registration's row. Alerts:   |
|                                  | the "Alerts on this device" row under                 |
|                                  | "Notifications". Permissions: the Phone rules row,    |
|                                  | while phones added any. Reviews: "Kept for <days>     |
|                                  | days" over "Each project sets it with                 |
|                                  | oracle.reviews.days.", while the reviews are read. A  |
|                                  | list with nothing in it is not drawn                  |
+----------------------------------+-------------------------------------------------------+
| The alert row's line             | On: "On: the Mac's alerts and the chain's notices     |
|                                  | reach this device, never for a review." Off: "Off.    |
|                                  | Turn them on to get the Mac's alerts and the chain's  |
|                                  | notices here, never for a review."                    |
+----------------------------------+-------------------------------------------------------+
| New session…                     | A pill in the Projects section's head, opening the    |
|                                  | sheet with the first project chosen; each project's   |
|                                  | row keeps its own                                     |
+----------------------------------+-------------------------------------------------------+
| A field and the refresh          | While the passkey's name or a decline's note has      |
|                                  | focus, a refresh does not redraw Settings or the      |
|                                  | signature screen, as it did not redraw the overview   |
|                                  | (BUG_175's hold); moving to another screen ends the   |
|                                  | hold                                                  |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: "Settings", the Settings sentence,
"Signing", "Permissions", "Waiting for your signature", "Signed", the
card's note, "Signature · {project}", "What it does", "Who asks, and why",
its sentence, "What you sign", "Sign with your passkey", the screen's
first line, the three sentences, "Sign a ruling", "Kept for {days} days" and its line. They
left it: "Signatures" and "Signed by {who}". Not changed here: the Reviews
tile and the Recent reviews feed (increment 3).

Owed on a phone: signing a request and declining one from its Needs you
card and from its screen, with Face ID, over HTTPS; and declining one over
plain HTTP.

As built in ADR-043 increment 3
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The "Nothing here needs you" list, screen 12 and the Chain screen's Reviews
row (:need:`DEC_ADR_043_I3`), drawn from this page's tokens and components
and the approved mockup's boards 1 and 3. Where the build decided what the
design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| The standing verdict             | The last verdict on each rule in the session. A       |
|                                  | landing counts its rules judged and their standing    |
|                                  | pass, fail and n/a; a superseded verdict is marked    |
|                                  | and counted nowhere, and reads as judged again        |
|                                  | (increment 4 below)                                   |
+----------------------------------+-------------------------------------------------------+
| Why a landing is named           | ``ReviewReader`` gives ``why``, in order:             |
|                                  | overturned, fail, ruling. The chip is the first; the  |
|                                  | note is the ruling's sentence where there is one,     |
|                                  | else the first reason's                               |
+----------------------------------+-------------------------------------------------------+
| The user's ruling                | Read from the session's own records: an ``excepted``  |
|                                  | mechanical finding (exception), a ``spent`` or        |
|                                  | ``one_shot`` grant, a forced advance (override). The  |
|                                  | signed rulings' log is not read: it names no session  |
+----------------------------------+-------------------------------------------------------+
| An overturn's follow-up          | The project's queue entry whose brief begins with the |
|                                  | follow-up's title; named until the entry is ``done``  |
+----------------------------------+-------------------------------------------------------+
| The commit not kept              | ``COMMIT_KEPT_SINCE`` (2026-12-08) beside the reader; |
|                                  | before it, "Landed before 8 December 2026, when       |
|                                  | invariant began keeping the landed commit"; on or     |
|                                  | after it, "The landed commit could not be kept"       |
+----------------------------------+-------------------------------------------------------+
| The list                         | After Projects: "Nothing here needs you" over a quiet |
|                                  | list of 64 px rows with a chevron, each opening the   |
|                                  | screen it names (``opens``). Reviews while the        |
|                                  | reviews are read; Leftovers while there are any. No   |
|                                  | row, no list                                          |
+----------------------------------+-------------------------------------------------------+
| The Reviews row's line           | "<n> landings in <days> days · <k> worth a look"; the |
|                                  | second part absent at none; "No landings in the last  |
|                                  | <days> days." at none; "The reviews cannot be read:   |
|                                  | …" when the read fails                                |
+----------------------------------+-------------------------------------------------------+
| The screen's first lines         | "What the agents judged on work that has already      |
|                                  | landed. Nothing here waits for you, and you sign none |
|                                  | of it. If a judgement looks wrong, overturn it and    |
|                                  | the work reopens." The middle sentence, which board 3 |
|                                  | does not draw, is the user's ruling of 2026-12-11     |
|                                  | (guideline 6), and screen 12 above now says it        |
+----------------------------------+-------------------------------------------------------+
| Worth a look                     | Newest first; three cards, then "<n> more", which     |
|                                  | shows the rest in place                               |
+----------------------------------+-------------------------------------------------------+
| All clear's periods              | The Mac's local days: "Today", "Yesterday", "Earlier  |
|                                  | this week" (from Monday), "Last week", then "Week of  |
|                                  | <d Month>". A row's line: "<n> landings · every one a |
|                                  | pass", or "· <m> with no rule to judge". A row opens  |
|                                  | in place to its landings                              |
+----------------------------------+-------------------------------------------------------+
| A landing                        | A disclosure here; since increment 4 a card or a list |
|                                  | row opening the landing's own screen. Its commit, its |
|                                  | session's id and each rule's id stay under Technical  |
|                                  | details, which no line shows                          |
+----------------------------------+-------------------------------------------------------+
| A landing's title                | The user's ruling of 2026-12-11: the session's name   |
|                                  | without its id; with no name, its last pipeline's     |
|                                  | task, else "Unnamed session", as a session's card     |
|                                  | (``panel.session_title``, the one function both       |
|                                  | call); never the session's id                         |
+----------------------------------+-------------------------------------------------------+
| A rule's title                   | The user's ruling of 2026-12-11, bringing             |
|                                  | :need:`DEC_ADR_043_D8`'s last point forward:          |
|                                  | ``project_settings`` loads the project's ruleset      |
|                                  | (``core/guidelines.load``, its store's under          |
|                                  | ``records.guidelines: store``) once a minute, and     |
|                                  | ``ReviewReader.verdicts`` gives each verdict          |
|                                  | ``title``, the rule's where the ruleset holds it,     |
|                                  | else its id (retired). No ruleset named: no failure,  |
|                                  | every title is the id. A named ruleset that does not  |
|                                  | load is the project's failed read, as its queue's is: |
|                                  | ``ruleset_error`` on the settings, an ``errors``      |
|                                  | entry with ``part`` ``ruleset``, and the screen's     |
|                                  | line "<project>: the rules' titles cannot be read, so |
|                                  | each rule goes by its id: <why>"; the last titles are |
|                                  | not kept. A verdict goes by its rule's title and      |
|                                  | "Pass", "Fail" or "Not applicable"; each rule's id is |
|                                  | a Technical line, "<title>: rule <id>"; Overturn…'s   |
|                                  | confirm asks                                          |
|                                  | "Overturn the verdict on <title>?"                    |
+----------------------------------+-------------------------------------------------------+
| The quiet card                   | Under All clear, while any: "<n> landings had no rule |
|                                  | to judge.", "<n> landed before 8 December 2026, when  |
|                                  | invariant began keeping the landed commit.", "<n>     |
|                                  | landed without their commit kept."                    |
+----------------------------------+-------------------------------------------------------+
| A failed read                    | The row's line and the screen say it; one project's,  |
|                                  | its queue's and its ruleset's included, is a line     |
|                                  | above the groups                                      |
+----------------------------------+-------------------------------------------------------+
| What went                        | The Recent reviews section, the Reviews tile and the  |
|                                  | strip's five-tile layout, the "New" chip, the         |
|                                  | browser's ``invariant-oracle-reviews-seen`` store and |
|                                  | the tiles' ``unseen``; the Leftovers card. No alert   |
|                                  | or push is sent for a landing or a verdict            |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: "Nothing here needs you", "Reviews"
(the screen and its row), the screen's sentence, "{n} landings in {days}
days", "{k} worth a look", "Worth a look · {k}", "All clear · {n}", "{n}
more", the periods, "{n} landings · every one a pass", "{m} with no rule to
judge", the three chips and their notes, the ruling's sentence and its
three parts, the quiet card's three sentences, "Landings are kept here for
{days} days.", "{n} rules judged", "judged again", "No rule applied to this
change", "Session {session}", the two commit sentences, the status words
"Pass", "Fail" and "Not applicable", and a rule id's Technical lines "Rule
{rule}" and "{title}: rule {rule}"; "Commit {commit}" now names the whole
commit, under Technical details, and Overturn…'s confirm names the rule by
its title. They left it: the Reviews tile's
"Reviews", "Recent reviews", "New", "Commit not recorded", "No verdicts
recorded", "{n} verdicts" and the Leftovers card's "N leftovers to tidy".
Built here of :need:`DEC_ADR_043_D8` (screen 13), by the user's ruling of
2026-12-11: each rule by its title, read by the ``Reviews`` port's reader,
and rule ids only under Technical details. Increment 4 built the rest ("As
built in ADR-043 increment 4" below).

Owed on a phone: the list, the Reviews screen with a named landing and a
period opened, and an overturn from it.

As built in ADR-043 increment 4
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Screen 13, and what opens it (:need:`DEC_ADR_043_I4`), drawn from this
page's tokens and components and the approved mockup's board 4. Where the
build decided what the design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| What opens it                    | A Worth a look card, one button (project and age, the |
|                                  | title with a chevron, chip, note); a landing of an    |
|                                  | opened period, a 64 px row: its title over "<project> |
|                                  | · landed <age> ago · <n> rules judged" ("No rule      |
|                                  | applied to this change" with none)                    |
+----------------------------------+-------------------------------------------------------+
| The way back                     | "‹ Reviews", to the place the user left: the opened   |
|                                  | periods, the unfolded "<n> more" and the scroll       |
|                                  | position                                              |
+----------------------------------+-------------------------------------------------------+
| What is asked                    | Under the count: "Nothing is asked of you here. The   |
|                                  | work has landed, and nothing changes if you do        |
|                                  | nothing." (guideline 6; not on board 4)               |
+----------------------------------+-------------------------------------------------------+
| The commit                       | Whole, under Technical details only. Board 4 writes   |
|                                  | its short form beside the count; guideline 5 keeps    |
|                                  | any commit off the surface                            |
+----------------------------------+-------------------------------------------------------+
| The kicker                       | "<project> · landed <age> ago"; "landed just now"     |
|                                  | under a minute                                        |
+----------------------------------+-------------------------------------------------------+
| The chips                        | "<k> fail", "<n> pass", "<m> not applicable", each    |
|                                  | only when it counts something: together, the rules    |
|                                  | judged                                                |
+----------------------------------+-------------------------------------------------------+
| The ruling it landed under       | "The work landed under your ruling: an exception to a |
|                                  | rule." (the wordings of increment 3) on each Did not  |
|                                  | pass card, or in the header when nothing failed. No   |
|                                  | time and no rule is claimed for it: a ruling is       |
|                                  | recorded per landing, with neither                    |
+----------------------------------+-------------------------------------------------------+
| A verdict you overturned         | In the header while it names the landing: "You        |
|                                  | overturned 1 verdict. Its follow-up is on the queue   |
|                                  | and has not landed yet."                              |
+----------------------------------+-------------------------------------------------------+
| Did not pass                     | One card per standing fail, in the order recorded;    |
|                                  | three, then "<n> more", which shows the rest in       |
|                                  | place, as Worth a look. The user's own fail adds      |
|                                  | "Overturned by the user"                              |
+----------------------------------+-------------------------------------------------------+
| Passed                           | Passes, then what does not apply: "Passed · <n>",     |
|                                  | "Passed · <n>, not applicable · <m>", or "Not         |
|                                  | applicable · <m>". Closed rows share a list; an       |
|                                  | opened row is a card in its place, and stays open     |
|                                  | across a refresh                                      |
+----------------------------------+-------------------------------------------------------+
| Why a rule does not apply        | "Does not apply: no executable change.", the          |
|                                  | condition the rule declares, in words; the read       |
|                                  | carries it apart from the cited lines (``na``)        |
+----------------------------------+-------------------------------------------------------+
| A rule judged again              | On its standing card or opened row: "An earlier       |
|                                  | verdict, judged again since: Fail. <its note>", one   |
|                                  | line each. It has no row of its own and stands on no  |
|                                  | count                                                 |
+----------------------------------+-------------------------------------------------------+
| A rule that goes by its id       | Where the project's ruleset does not load, the header |
|                                  | of a landing with rules judged says the Reviews       |
|                                  | screen's sentence, "<project>: the rules' titles      |
|                                  | cannot be read, so each rule goes by its id: <why>":  |
|                                  | an id shows only while the screen says why            |
+----------------------------------+-------------------------------------------------------+
| Overturn…                        | In an opened row the read offers it on: the field and |
|                                  | the button at once. The quiet card about overturning  |
|                                  | is drawn only where a verdict can be overturned       |
+----------------------------------+-------------------------------------------------------+
| Technical details                | The whole commit (none where none was kept), the      |
|                                  | session's id, then one line per verdict: "<title>:    |
|                                  | rule <id>", "judged again since", and who judged it   |
|                                  | on which model, or "Not stamped"; a superseded        |
|                                  | verdict's line ends with what it cited                |
+----------------------------------+-------------------------------------------------------+
| The read                         | The head is in the state view                         |
|                                  | (``view.reviews.landings``, by the landing's id), so  |
|                                  | it draws at once, over "Reading…" until ``GET         |
|                                  | /api/review`` answers ``failed``, ``passed``,         |
|                                  | ``offered`` and ``technical``. A failure is the       |
|                                  | problem inset; the next opening reads again           |
+----------------------------------+-------------------------------------------------------+
| A landing that leaves the read   | The screen stays, with the back link, why the read    |
|                                  | failed where it did, "This landing cannot be shown    |
|                                  | now. Nothing here waits for you." and how long        |
|                                  | landings are kept; the next read that has it draws it |
|                                  | again. With no reader, the overview                   |
+----------------------------------+-------------------------------------------------------+
| A note being typed               | While the field has focus a refresh draws nothing,    |
|                                  | and the draft survives a redraw. Going to another     |
|                                  | screen, the phone's back gesture included, ends the   |
|                                  | hold                                                  |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: the kicker's two forms, the period
row's line, "{n} pass", "{n} not applicable", the line saying nothing is asked,
the landing's ruling sentence, "Did not pass", the three Passed headings, "A
fail cannot be overturned: it already stands against the work.", "Does not
apply: {why}.", the two earlier-verdict sentences, "judged again since", "1 to
280 characters", the overturning sentence and "This landing cannot be shown
now. Nothing here waits for you." "Why, for the session" is now "Disagree? Say why,
for the session". They left it: "judged again" as the end of a head, and the
second "Overturn…" (one button now).

Owed on a phone: a landing opened from a Worth a look card and from a period,
the way back to the same place, and an overturn from an opened row.

As built in ADR-043 increment 5
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A proposal's card, its fold row and the Chain screen's Proposed rows
(:need:`DEC_ADR_043_I5`), drawn from this page's tokens and components and
the approved mockup's board 1: the card's button grid is the stall card's
two-column grid, the fold row is the 64 px list row with a chevron, and the
rows' pills wrap as a queue row's controls do. Where the build decided what
the design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| The queue's new verb             | ``invariant queue accept Q<n> [--if-queued-at N]``:   |
|                                  | a queued entry of the ``propose`` mode loses its mode |
|                                  | where it stands; nothing else of it changes. Refused, |
|                                  | writing nothing, for an entry that is not queued, not |
|                                  | a proposal, or no longer at the position the confirm  |
|                                  | saw                                                   |
+----------------------------------+-------------------------------------------------------+
| What a proposed entry runs       | Add to queue…: ``queue accept Q<n> --if-queued-at     |
|                                  | <position>``. Start now…: ``oracle chain start        |
|                                  | <project> --entry Q<n>``. Dismiss…: ``queue remove    |
|                                  | Q<n> --if-queued-at <position>``, Remove…'s command   |
+----------------------------------+-------------------------------------------------------+
| A backlog proposal (no entry)    | Add to queue…: ``queue add <item>``, the user's add,  |
|                                  | at the end of the queue. Start now…: ``--item``.      |
|                                  | Dismiss… is not offered: no entry to take off, and    |
|                                  | the item stays open on the backlog as it would        |
+----------------------------------+-------------------------------------------------------+
| A proposal the chain setting     | Under ``oracle.chain.queue`` or ``oracle.chain.       |
| makes                            | backlog`` ``propose``, an ordinary or mirrored entry: |
|                                  | on the queue already, so no Add to queue… (``accept`` |
|                                  | refuses it), where D9 reads that every proposal has   |
|                                  | it; its note is "It is on the queue, but <project>    |
|                                  | starts it only when you do."                          |
+----------------------------------+-------------------------------------------------------+
| A proposal with nothing to press | One case: the chain setting proposes the entry,       |
|                                  | another queued entry waits on it, and the chain       |
|                                  | follows a start. No card, and not in the fold row's   |
|                                  | count or the Need you tile: it is dropped before the  |
|                                  | first three are taken. Its Chain screen row stays and |
|                                  | says when: "You can start it here once that work      |
|                                  | ends."                                                |
+----------------------------------+-------------------------------------------------------+
| When each is offered             | Add to queue… and Dismiss… whatever the chain does;   |
|                                  | Start now… only while the chain follows no start;     |
|                                  | Dismiss… not on an entry a queued entry waits on      |
+----------------------------------+-------------------------------------------------------+
| The card                         | The project and age, the ref or the item's title, the |
|                                  | chip (needs tone), the note, and the grid "Add to     |
|                                  | queue…" (primary), "Start now…", "Dismiss…", Details. |
|                                  | The chip is "Proposed by a session" on an entry of    |
|                                  | the ``propose`` mode; on what the chain setting       |
|                                  | offers, "Proposed from the queue" for an entry and    |
|                                  | "Proposed from the backlog" for an item               |
+----------------------------------+-------------------------------------------------------+
| The note                         | "Not on the queue. It runs only if you take it.";     |
|                                  | while the chain follows a start, then "It cannot      |
|                                  | start now: <project> is running other work."          |
+----------------------------------+-------------------------------------------------------+
| Folding                          | A project's first three proposals with an action, the |
|                                  | queue's order then the backlog's, are cards; the rest |
|                                  | of those one row,                                     |
|                                  | "<n> more proposals from sessions" ("1 more proposal  |
|                                  | from a session") over the project's name, with a      |
|                                  | chevron, opening its Chain screen; counted once in    |
|                                  | the Need you tile and the title. "from sessions" is   |
|                                  | left out ("<n> more proposals", "1 more proposal")    |
|                                  | when the chain setting made any of them               |
+----------------------------------+-------------------------------------------------------+
| How the page picks a drawing     | A table by the card's ``kind``: ``signing``, ``fold`` |
|                                  | and ``start`` are entries; any other card is the full |
|                                  | card, or the compact one in a compact group           |
+----------------------------------+-------------------------------------------------------+
| The Chain screen's rows          | The title over the card's note, then the pills "Add   |
|                                  | to queue…", "Start now…", "Dismiss…" where offered,   |
|                                  | wrapping under the text; every queued proposed entry, |
|                                  | not folded                                            |
+----------------------------------+-------------------------------------------------------+
| The sheets                       | "Add Q<n> to the queue?" ("Add <item> to the          |
|                                  | queue?"), button "Add to queue"; "Dismiss Q<n>?",     |
|                                  | button "Remove from queue", Remove…'s deed, since it  |
|                                  | runs Remove…'s command; Start now… opens Start's      |
|                                  | sheet                                                 |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: "Proposed by a session", "Proposed
from the queue", "Proposed from the backlog", "Not on the
queue. It runs only if you take it.", "It is on the queue, but {project}
starts it only when you do.", "It cannot start now: {project} is running
other work.", "You can start it here once that work ends.", "Add to queue…",
"Start now…", "Dismiss…", "{n} more proposals from sessions", "1 more
proposal from a session", "{n} more proposals" and "1 more proposal". They left the
chain's table: the chip "Proposed", and the Proposed rows' lines "From the
queue: it starts only when you start it." and "The backlog's first ready
item, offered because nothing is queued.". The Proposed rows' "Start…" pill
went; "Start…" stays on the Now card.

Owed on a phone: Add to queue…, Start now… and Dismiss… from a card and from
the Chain screen, and the fold row opening the Chain screen.

As built in ADR-043 increment 6
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every remaining row and screen read against the seven guidelines
(:need:`DEC_ADR_043_I6`, rulings 12 to 15 of ADR-043). No section, screen,
component or kind of row is new: each fix is a sentence, the "<n> more" fold
row of Worth a look, the "Show <n> more" row of Leftovers, or a closed
Technical details disclosure.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| A session that reported it is    | One card, its own, under Needs you (``Group.causes``  |
| stuck (ruling 12)                | takes ``stuck`` with cause ``reported`` before        |
|                                  | Problems): the chip "Stuck", the note "It reported    |
|                                  | that it needs you: <note>" ("…that it is blocked",    |
|                                  | "…that it is stuck"), and Reply… with Details where   |
|                                  | the page sends to its window. No step button on the   |
|                                  | card, with Reply… or without: the step stays the      |
|                                  | detail's Suggested next step. Without Reply… the note |
|                                  | ends "Answer it in its own window on the Mac." The    |
|                                  | chain's stuck card is gone; the chain line keeps " ·  |
|                                  | 1 stuck"                                              |
+----------------------------------+-------------------------------------------------------+
| What a card asks                 | One table keyed by signal kind and cause (``_ASKS``): |
|                                  | each entry's note words, whether it offers Reply…,    |
|                                  | whether its step is withheld from the card, and where |
|                                  | to act without an action. A question or permission    |
|                                  | prompt read but not answerable here ends "Answer it   |
|                                  | in its own window on the Mac."                        |
+----------------------------------+-------------------------------------------------------+
| Docs free (ruling 13)            | Reply… where the page sends, the note "Tell Claude to |
|                                  | go on."; without an action, "Tell Claude to go on, in |
|                                  | its own window on the Mac."                           |
+----------------------------------+-------------------------------------------------------+
| The usage over its cap (ruling   | No card. A held project's chain line reads "Chain:    |
| 14)                              | held until the week's usage falls", or "Chain: held   |
|                                  | until the week's usage can be read", whose card stays |
|                                  | with Go ahead…. Each status, and each hold of a held  |
|                                  | chain, is one entry keyed by (status, hold)           |
|                                  | (``_CHAIN_WORDS``): its line's word, its Chain        |
|                                  | screen's first line and Start suffix, and whether the |
|                                  | hold is a card                                        |
+----------------------------------+-------------------------------------------------------+
| Folding (ruling 15)              | Problems, Working and Idle show three cards, then     |
|                                  | "<n> more", which shows the rest in place and stays   |
|                                  | shown across a refresh and the way back. Needs you is |
|                                  | not folded beyond its proposals and loops. The tiles  |
|                                  | count every card                                      |
+----------------------------------+-------------------------------------------------------+
| A card with nothing to press     | Its note ends with one sentence, by the first that    |
| (guideline 1)                    | holds: "Write it in its own window on the Mac."       |
|                                  | (waiting for input); "This page cannot re-run these   |
|                                  | tests. Run them from the session's own window on the  |
|                                  | Mac."; "Fix it on the Mac: Technical details, under   |
|                                  | Details, says what stops the read."; "This page       |
|                                  | cannot run it. Details has the command to run on the  |
|                                  | Mac."; "Go on with it in its own window on the Mac."  |
+----------------------------------+-------------------------------------------------------+
| One unreadable record            | "Cannot read this record", "invariant cannot read     |
|                                  | this session's record.", by the ``error`` signal's    |
|                                  | cause ``record``, which ``oracle/signals`` gives a    |
|                                  | row that names a session                              |
+----------------------------------+-------------------------------------------------------+
| The oracle out of date           | "It restarts itself within a minute. If this is still |
|                                  | here after that, restart it on the Mac: Details has   |
|                                  | the command." or "Restart it on the Mac: Details has  |
|                                  | the command.", then "Not read: <names>."              |
+----------------------------------+-------------------------------------------------------+
| A screen's first line            | Under the chips of a session's detail and its         |
| (guideline 6)                    | Conversation: "Claude waits for you. Nothing more     |
|                                  | happens here until you answer." (waiting, or a stuck  |
|                                  | report); "It waits for you to merge it. Until you do, |
|                                  | its work stays off the main branch."; "It waits for   |
|                                  | you to run the review. …"; "It waits for you to say   |
|                                  | go on. Until you do, it keeps the docs from other     |
|                                  | sessions."; "Nothing is asked of you while Claude     |
|                                  | works on it. If you do nothing, it goes on." (tests   |
|                                  | or a check failed while it works); "It needs you to   |
|                                  | look. If you do nothing, Claude may go on by itself   |
|                                  | or stay stuck." (no progress); "It needs you to look. |
|                                  | If you do nothing, it stays as it is."; "Nothing      |
|                                  | happens here until you resume it. If you leave it, it |
|                                  | stays as it is." (paused); "Nothing is asked of you.  |
|                                  | If you leave it, its folder and branch stay."         |
|                                  | (merged); "Nothing is asked of you. It takes its turn |
|                                  | when the docs are free."; "Nothing is asked of you.   |
|                                  | Claude goes on by itself." (working); else "Nothing   |
|                                  | is asked of you, and nothing happens here until you   |
|                                  | write to Claude." The Chain screen's, by status:      |
|                                  | "Nothing is asked of you. Leave it and the chain goes |
|                                  | on by itself." (running, starting); "Nothing is asked |
|                                  | of you. If you do nothing, the queued work waits for  |
|                                  | a session here to finish." with " You can start it    |
|                                  | yourself below." where Start… is drawn (waiting);     |
|                                  | "Nothing is asked of you. Nothing starts until work   |
|                                  | is queued." (idle); "It waits for you to resume it.   |
|                                  | Until you do, no finished session hands over."        |
|                                  | (paused); "It waits for you to drop one wait in the   |
|                                  | loop. Until you do, nothing here starts on its own."; |
|                                  | "If you do nothing, the chain waits for a fresh       |
|                                  | reading." (held, unknown); "Nothing is asked of you.  |
|                                  | The chain goes on when the week's figure falls."      |
|                                  | (held, over); "Nothing can be done here until         |
|                                  | invariant can read it. Technical details says why."   |
+----------------------------------+-------------------------------------------------------+
| Sheets                           | The expiry line: "Nothing happens unless you confirm  |
|                                  | it. This expires in M:SS". The phone rule's removal:  |
|                                  | "If you cancel, the rule stays and Claude goes on     |
|                                  | using it."                                            |
+----------------------------------+-------------------------------------------------------+
| Plain words on sheets            | The place "In <project> › this session's folder";     |
| (guideline 5)                    | "The folder of <title>", "The branch of <title>";     |
|                                  | "The Claude window in <project>, idle <age>". The     |
|                                  | folder, branch, window and process by name sit in the |
|                                  | closed "Exact command" toggle                         |
+----------------------------------+-------------------------------------------------------+
| Leftovers                        | Intro ends "Left alone, they stay as they are.";      |
|                                  | "Nothing is left over." when empty. A window's line   |
|                                  | is its state ("Cannot tell whether it is still open", |
|                                  | "Two processes claim it" in place of "Process id not  |
|                                  | recorded" and "Its process ids disagree"), and a      |
|                                  | folder is "<project> · left-over folder" over "No     |
|                                  | session uses it. Technical details has its name." A   |
|                                  | closed Technical details ends the screen: "<project>  |
|                                  | · window <id>" and "<project> · folder <name> ·       |
|                                  | branch <branch>"                                      |
+----------------------------------+-------------------------------------------------------+
| The Chain screen's queue         | Its first three entries and every entry in a loop,    |
| (guideline 4)                    | then "Show <n> more". The waiting window's line "It   |
|                                  | starts the next queued work by itself when there is   |
|                                  | some.", its name under Technical details. The loop    |
|                                  | fold card's note ends "The Chain screen marks each    |
|                                  | entry in a loop; its Technical details has the        |
|                                  | command for each."                                    |
+----------------------------------+-------------------------------------------------------+
| The header's notices             | The watcher's banner: "The oracle on the Mac is not   |
|                                  | keeping this page up to date, so the page reads the   |
|                                  | Mac itself. To fix it, run on the Mac: invariant      |
|                                  | oracle install." Plain HTTP: "This page is not over   |
|                                  | HTTPS, so signing and alerts are off. The Mac has no  |
|                                  | certificate from Tailscale yet. To see why, run on    |
|                                  | the Mac: invariant oracle status." An unpaired        |
|                                  | device: "This device is not paired any more, so       |
|                                  | nothing here is up to date. On the Mac, run invariant |
|                                  | oracle web pair and open the link it prints."         |
+----------------------------------+-------------------------------------------------------+
| Phone rules                      | Intro ends "Nothing here waits for you: left alone,   |
|                                  | each rule stays."; back link "Settings"; a failed     |
|                                  | read "The phone rules cannot be read: <why>", with no |
|                                  | claim that there are none                             |
+----------------------------------+-------------------------------------------------------+
| Conversation                     | "Send from here works for Terminal windows only.      |
|                                  | Write to this one where it runs."; an unconfirmed     |
|                                  | "always" adds its reason ("Several rules appeared in  |
|                                  | the Mac's settings; each is under Phone rules.")      |
+----------------------------------+-------------------------------------------------------+
| Pairing pages                    | "Until you do, this device sees nothing."             |
+----------------------------------+-------------------------------------------------------+
| An overturn refused              | Names the rule by its title                           |
+----------------------------------+-------------------------------------------------------+

Not changed, by reading: a wait or a signing request is never folded
(guideline 2); the overview's first line is the strip; "invariant said: …"
quotes a command's own line; queue numbers and work item ids are not among
guideline 5's kinds.

Owed on a phone: Reply… on a stuck session's card and on a docs-free card, a
folded Idle group opened, and the Chain screen's queue unfolded.

Every way to settle it: the design of record (ADR-044)
------------------------------------------------------

**Approved 2026-12-22, not built** (ADR-044 :ref:`ruling 7
<adr-044-ruling-7>`). ADR-044's increment 4 builds the signature screen's
part and its increment 5 the stuck session's; until then the sections above
describe what the page serves. This section copies what the build needs from
the approved mockup, and wins where the two disagree. It changes screen 11
and screen 2 and one sentence of a card. No screen and no token is new. Two
kinds of block are new and approved with it: the block that says what
follows, and the row of a way that opens in place.

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/DMvgaeWmaDMYUtNVnP8AuM (boards: 1 the
cards under Needs you; 2 a signature, nothing opened; 3 one other way
opened; 3b after asking; 4 a permanent case; 6 a stuck session; 6b no window
to write to; and the alternative to board 2, the ways before the buttons,
which the user did not choose).

.. mermaid::

   stateDiagram-v2
       Overview --> Signature: a signing request's card
       Signature --> Signature: a way opens in place
       Signature --> Asked: Ask for this instead (declines this request, naming the way)
       Asked --> Overview: back; the agent files a new request, or fixes the cause
       Overview --> Detail: a stuck session's card, Details
       Detail --> Detail: a way opens in place
       Detail --> Conversation: Tell the session to do this (one message, with Undo)

**The words** of every way (its title, its sentence, its fields, its reason
when it is not possible) come with the data the page is handed, from
``core/routes`` (:need:`DEC_ADR_044_D1`, :need:`DEC_ADR_044_D2`). Those are
plain words only: none holds a command, an option or an id, so the page
draws them as they are (guideline 5). A way's command is a field of its own,
drawn only as a line to copy in an inset monospace block. The line that
takes a way back and the check's own fix lines are the terminal's and are
not drawn.
``panel.WORDS`` gains only the labels and buttons below. One piece of
``oracle/webpage`` draws the list for both screens.

What follows
~~~~~~~~~~~~

One block, on both screens and in every opened way but the fix, never behind
a tap of its own. It holds the sentence of :need:`DEC_ADR_044_D3` for this
case, whole. A permanent one is an inset block in the attention colour
(``accent-needs`` text on ``tile-needs``, radius 14, padding 12 × 14, 15 px)
and begins "Permanent." One that comes back is the same block on
``surface-inset`` in ``text-tertiary`` and begins "It comes back."; the
mockup draws only permanent cases, so this pairing is a *design reading*. A
rule's own sentence stands under it as "This rule adds: …"
(:need:`DEC_ADR_044_D5`). No chip stands in for it.

11 · A signature, with the other ways (approved, not built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The card keeps its place, chip, note and buttons; its title names the rule
by its title: "Let “Open/closed” through once". The screen, top to bottom;
what is new is marked:

1. The back link, the kicker, the question as the title ("Let “Open/closed”
   through once?"), the chip, and the first line, as today.
2. The card "What it does": the way's own sentence with how far it reaches;
   *new*, what follows; *new*, a note line saying where it is recorded. For
   an exception under a permanent answer the block ends "You can take the
   exception out later, but not this effect."
3. *New:* a closed row in a card of its own, "More about this choice",
   opening to "When it is right", "How far it reaches", "What is not
   checked", "How it is undone", "For" and "Against". For "Let it through
   once", "How it is undone" reads "Before the landing it can be taken back.
   After it, only a new change repairs the work."
4. "Who asks, and why" and "What you sign", as today.
5. "Sign with your passkey" and "Decline…", as today.
6. *New:* the group **Other ways to settle this**, after the buttons
   (ruling 7).
7. The three sentences and Technical details, as today.

**The list** is one grouped list of rows (min height 64), the fix first. A
closed row has the title and one 13 px line under it, with a chevron. The fix
carries the chip "Recommended" (working tone) and the line "The session fixes
it. You sign nothing."; every other row's line is its "Right when …". A way
that can be taken only at the Mac carries the chip "Only at the Mac" (idle
tone). The list is never folded: these are the alternatives of one choice,
not like items (guideline 4). The last row is "Not possible here" over "What
you might look for and will not find, and why."; it opens to each way that is
not offered, its title over its reason.

**An opened way**, in place:

- what it does, in one sentence;
- what follows, for that way, in the block above;
- six labels, each over its plain text: "How far it reaches", "What is not
  checked", "Where it is recorded", "How it is undone", "For", "Against";
- a note, where the way has one ("If other files of this change fall under
  the rule, it is judged again over those."; "A rule can also be switched
  off and kept. To have that instead, say so when you ask.");
- the field "Say more to the agent (optional)", at most 280 characters, as
  Decline…'s, and "Ask for this instead" (secondary, 52 px);
- under it, "This declines the request above. The agent then asks you to
  sign this one."; for the fix, "This declines the request above. The
  session then fixes it, and asks you for nothing.";
- a way only at the Mac has, in place of the field and the button, "Run
  this line at the Mac:" over the line in an inset block.

**After asking**, the opened way holds an inset note in place of its field
and button: "Asked for “Allow this file” instead. The agent will send you a
new request."; for the fix, "Asked for “Fix the cause” instead. The session
fixes it now." Sign and Decline… go, since the request is declined, and the
screen leaves with the request. A failure is the problem-coloured inset,
"Not asked: {error}". A refresh does not redraw the screen while the field
has focus, and an opened way stays open across one.

Over plain HTTP the list and its button work, as Decline… does; only signing
needs HTTPS. A request that carries no ways (one about no blocked check, or
one filed by an older invariant) is drawn as today.

2 · Session detail, of a session a check stopped (approved, not built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**The card** of a session that reported it is stuck gains one sentence at
the end of its note: "Stopped by “Open/closed”.", or "Stopped by
“Open/closed” and 2 more." Its chip, Reply… and Details are unchanged.

**The detail** gains, after its first line ("Claude waits for you. Nothing
more happens here until you answer."):

1. The card **What stops it**: the rule or check by its title, what was
   found in one or two plain sentences (the judge's note, or the sentence
   for what stands against it), then what follows, begun "If it lands
   without a fix: permanent. …". The check's own message, with its ids, is
   under Technical details. One card per rule; past three, "<n> more".
2. The group **Ways to settle this**: the same list, the fix first. A
   session stopped by several rules has one list under each card.
3. "Reply…" (secondary, 52 px), for an answer that is none of them.

An opened way has the field "Say more to the session (optional)" and the
button "Tell the session to do this" (secondary, 52 px); under it "A choice
that needs your signature comes back here for you to sign.", or for the fix
"The session goes on and fixes it. You sign nothing." The tap sends one
message and opens the Conversation, where the send is shown with its Undo.
The message is the user's turn there, so it names the rule and the way by
their titles and holds no rule id (guideline 5): "About “Open/closed”: I
choose “Allow this file”. Do it now. If it needs my signature, file the
request and wait. Take no other way past this rule.", then what the field
holds. The agent finds both by title in what the command printed
(:need:`DEC_ADR_044_D9`).

**With no window to write to**, there is no field, no button and no Reply…:
an opened way has "Answer it in its own window on the Mac, with this line:"
over its line in an inset block (for the fix, the sentence to type, "Fix
what stops the landing."), and after the list stands "This page cannot write to the
session's window. Answer it in its own window on the Mac."

Not drawn by the mockup (*design readings*): the detail's "More actions",
"Recent" and Technical details stay after these parts, and its "Suggested
next step" goes where it only names what is owed; a session whose request is
open says "It waits for your signature.", opening that request, and shows no
list; and when what was found cannot be read, the card says "What it found
cannot be read now." and still lists the ways.

Corrected on purpose
~~~~~~~~~~~~~~~~~~~~

Where the build does not follow the board to the letter:

- "A choice that needs your signature comes back here for you to sign.",
  where the first drawing said "A route": the page never says "route".
- The chip "Stuck" keeps the needs tone the page serves
  (:ref:`ADR-043 ruling 12 <adr-043-ruling-12>`: such a session waits on
  the user); the boards draw it in the problem tone.
- A line to copy carries every option its command needs, the name of who
  rules included. The boards shorten it.
- "Let everything through, this once" loses its chip and its line and gains
  the button once increment 6 is built (:need:`DEC_ADR_044_D10`).

Words
~~~~~

These join ``panel.WORDS`` as increments 4 and 5 build their parts: "Other
ways to settle this", "Ways to settle this", "Recommended", "Only at the
Mac", "More about this choice", "When it is right", "Not possible here",
"What you might look for and will not find, and why.", the six labels of an
opened way, "This rule adds: {sentence}", "If it lands without a fix:
{follows}", "Say more to the agent (optional)", "Say more to the session
(optional)", "Ask for this instead", "Tell the session to do this", the
sentences under each button, "Asked for “{way}” instead." with its two
endings, "Not asked: {error}", "Run this line at the Mac:", "Answer it in
its own window on the Mac, with this line:", "This page cannot write to the
session's window. Answer it in its own window on the Mac.", "What stops
it", "Stopped by “{rule}”.", "Stopped by “{rule}” and {n} more.", "It waits
for your signature.", "What it found cannot be read now." The entries of
``_RULINGS`` for ``guidelines except``, ``loosen``, ``retire``, ``override``
and the two plug-in rulings leave it. The titles ``_RULES`` holds for a few
checks give way to each check's own ``title`` (increment 2).


The line map: the design of record (ADR-045)
--------------------------------------------

**Mockup approved 2026-12-22, record accepted 2026-12-23, not built** (ADR-045
:ref:`ruling 15 <adr-045-ruling-15>`). The oracle becomes a Next.js app; its
decisions and increments are :need:`DEC_ADR_045`'s. This section describes each
board of the approved canvas in full, because the canvas is not in the
repository, and wins where the two disagree. One part is held elsewhere until the
user has signed for it: what a project's line draws, in :need:`DEC_ADR_045_D24`
("The line itself" below). Until an increment lands, the
sections above describe what the page serves. The boards were drawn with the
user's own projects; this page uses made-up ones ("Billing", "Website").

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/A77jp7GKt8FjrhXQ4CwZS7 (the canvas "Oracle
redesign: styles", page "The design"; its page "Three styles" holds the three
styles the user chose from).

.. mermaid::

   stateDiagram-v2
       [*] --> Queues
       Queues --> Stop: tap a stop, or a card's button
       Queues --> Project: tap a line's name, or a count at its end
       Project --> Stop: tap a stop
       Project --> Settings: Settings
       Stop --> Page: Read its design
       Stop --> Conversation: Open the conversation (second round)
       Queues --> Documents: the header
       Documents --> Search: type
       Documents --> Page: a book, or something new
       Search --> Page: a hit
       Page --> Draft: Show the draft
       Draft --> Page: Show what has landed
       Page --> Note: Leave a note
       Page --> Queues: Show it on the line
       Queues --> Settings: the header
       Settings --> Setting: tap a row
       Setting --> Saved: Save (free, or safer)
       Setting --> Passkey: Sign and save (looser)
       Passkey --> Saved: Use my passkey
       Passkey --> Setting: Go back

Tokens of the line map
~~~~~~~~~~~~~~~~~~~~~~

Every colour has a dark and a light value; the device chooses
(ADR-045 :ref:`ruling 10 <adr-045-ruling-10>`).

.. list-table::
   :header-rows: 1
   :widths: 18 16 16 50

   * - Name
     - Dark
     - Light
     - Used for
   * - ``bg``
     - ``#0F2A43``
     - ``#FFFFFF``
     - the page
   * - ``panel``
     - ``#17395A``
     - ``#EDF3F8``
     - cards, groups, the header's tabs, a chosen chapter
   * - ``sheet``
     - ``#1D466D``
     - ``#FFFFFF``
     - a sheet over the page
   * - ``rule``
     - ``#3A5F84``
     - ``#C5D3DF``
     - a line between rows
   * - ``ink``
     - ``#FFFFFF``
     - ``#0F2A43``
     - text; the chosen tab's ground
   * - ``dim``
     - ``#B9CAD9``
     - ``#4A6177``
     - second lines, counts, idle and offered stops
   * - ``edge``
     - ``#7FA0BC``
     - ``#6C869D``
     - the outline of a second button or a field
   * - ``warn``
     - ``#FFE14D``
     - ``#7A5B00``
     - the lock, "asks you" as text
   * - ``pick``
     - ``#FFE14D``
     - ``#C79A00``
     - the chosen choice, the tapped part of a diagram
   * - ``bad``
     - ``#FFB4AD``
     - ``#A8261C``
     - text of what failed or cannot start
   * - ``stop``
     - ``#FF8A80``
     - ``#D9483B``
     - the mark of what failed or cannot start
   * - ``add``
     - ``#1C5A4A``
     - ``#D8F3E6``
     - new text in a draft
   * - ``group-1`` to ``-3``
     - ``#7FA8FF``, ``#5FD0C2``, ``#C3A3FF``
     - ``#2459D6``, ``#0C7F72``, ``#7340D3``
     - the layers in a diagram: Archviz's primary, secondary and tertiary
       roles

- **The main button** is ``#FFE14D`` with ``#0F2A43`` text in both palettes:
  one per screen or sheet. Other buttons are outlined in ``edge``. Both are 48
  px high, fully rounded, 16 px bold.
- **A project's colour** is one of five, in the order the projects are
  registered, and starts again after the fifth. Dark: ``#4FC3F7``,
  ``#FFB74D``, ``#F48FB1``, ``#AED581``, ``#CE93D8``. Light: ``#0277A8``,
  ``#A85B00``, ``#B8326B``, ``#4C7A1D``, ``#7B3FA0``. It never says a state.
- **Type** is Overpass at 400, 700 and 800, shipped with the app, with the
  system's font behind it. The title "Oracle" is 27 px on a phone and 36 on a
  Mac; a line's name 21; reading text 18 over 29; rows 16 or 17; second lines
  13 to 15.
- **Space.** Side margin 18 px on a phone, 44 on a Mac. Cards and groups have
  a radius of 14, a phone's sheet 22 at its top. Every target is at least 44
  px.
- **Sheets.** On a phone a sheet rises from the bottom, at most 92 % of the
  height, over a dark veil. On a Mac it is a panel of 440 px at the right, with
  no veil.

The header, on every screen
~~~~~~~~~~~~~~~~~~~~~~~~~~~

"Oracle" at the left; at the right, on a phone under it, one rounded bar with
Queues, Documents and Settings. The current one is filled with ``ink``.

Boards 1 and 2 · All queues, and scrolled back
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Top to bottom:

1. **What waits,** two cards beside each other on a Mac: the project's name in
   bold, what is asked or wrong, what stands still, and one button,
   or, where nothing can be done from here, one sentence saying where to act
   (guideline 1), as a lost window's card does today ("On the Mac, resume the session
   in a new window."). "**Billing asks:**
   the import is built, but its last test run was stopped from outside. Run it
   again? Nothing else starts in Billing until you answer." with the main button
   "Answer", which opens the question; "**Website:** 7 trials can never start,
   because the task before them failed. They wait until you decide; the rest goes
   on." with the outlined "Choose what to do", which opens the sheet.

   **What folds** (guideline 4, as ADR-043 :ref:`ruling 15 <adr-043-ruling-15>`
   applies it):

   - *Never folded:* a card somebody waits on, one each however many there are: a
     question, put off or not, a permission, an input, a signature, a stuck
     session, a finished session, free docs, and a lost window that is stuck, which
     holds its project until the user acts. Each is a different thing to decide.
   - *Folded past three of one project:* proposals, into one row "<n> more
     proposals", as today (:need:`DEC_ADR_043_I5`).
   - *Folded past three over all projects,* into one row "<n> more" that opens them
     in place: loops of waits, as today; and, each kind by itself, tasks that can never
     start, and checks or hooks that failed. The rest of the project goes on beside
     them. One that holds its project is a card of the first kind.
   - *No card at all:* a window the chain is reopening by itself, and a project held
     up by open windows. Nothing is asked of the user there; the line says it.
   - Tasks that share one cause are one card from the start ("7 trials").

2. **One line per project.** Its head: the name in its colour (a button to the
   project's own screen), the line's sentence, then in ``dim`` how much is to do
   and finished ("37 to do, 36 finished"), and at the right "Now". What the line
   under it draws is **not on this page yet**: see "The line itself" below.
3. **The counts,** in ``dim``: "118 landings in 14 days, 4 worth a look", "15
   % of this week's allowance used". The second is text and opens nothing yet
   ("Not drawn yet" below).

The line itself: held in ADR-045
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Builders: read** :need:`DEC_ADR_045_D24` **for boards 1, 2 and 4.** It holds the
whole description of the line and of one project's screen: the rail, each kind of
stop and its mark, how far the line scrolls, and several running tasks.

It is not here because two of this page's guidelines, as they are in force, say
that information is counted and that only exceptions are named
(``oracle.information-is-counted``, ``oracle.only-exceptions-are-named``). The user
ruled one exception, for a project's line (ADR-045 :ref:`ruling 14
<adr-045-ruling-14>`), and signs its exact words in increment 1
(:need:`DEC_ADR_045_D4`). Until then this page may not describe the stops one by
one, and nothing draws them. ADR-045's increment 6 moves that description here,
before its code. Everything else on this page is counted.

Board 3 · A stop, tapped
~~~~~~~~~~~~~~~~~~~~~~~~

A sheet: the project in its colour, the title (24 px), Close; how it stands in
bold; one or two sentences saying what that means and what happens if the user
does nothing; then its actions, the first as the main button. The sentences:

- *Finished:* "It landed and every check on it passed."
- *Failed:* "It stopped before it was finished. A later task took the work
  over."
- *Running:* "It is working in its own window on the Mac. The next ready task
  starts by itself when it is done."
- *Asks you:* the session's own question.
- *Ready:* "Nothing holds it. It starts when its turn comes."
- *Waits:* "It starts by itself once the task it waits for has landed."
- *Can never start:* what it waits for and why that will not come, "so they
  will wait for ever unless you decide."
- *Held up:* "Two Claude windows are open in Website, and only one may work at
  a time. Close them and this task starts by itself."
- *Quiet:* "Nothing has happened in this window for days, and it keeps the
  project's next task from starting."
- *Offer:* "It was suggested, not decided. It never starts unless you take it."

The actions of each kind, first to last: *finished* Read its design, See what
changed; *failed* See why it failed, Try it again; *running* Open the
conversation, Read its design, Pause after this task; *asks you* Open the
question; *ready* Start it next, Read its design, Move it, Change model or
effort, Take it off; *waits* Stop waiting, Move it, Take it off; *can
never start* Try the failed task again, Start without it, Take these off; *held
up* Show the windows, Close the windows; *quiet* Open the conversation, Close
the window; *offer* Add it to the queue, Dismiss. An action that destroys or
starts something still opens its confirm (:need:`DEC_ADR_009_D6`,
:need:`DEC_ADR_009_D7`). One the engine would refuse is not drawn.

Board 5 · Settings
~~~~~~~~~~~~~~~~~~

A row of project buttons in their colours, the current one filled. Then the
lock and "A lock means: making it safer is free, making it looser asks for your
passkey." Then six groups, in one column on a phone and two on a Mac:

- **Queue:** Start the next task by itself; Take work from the backlog; Tasks
  started a day; Weekly allowance it may use; Hours it may start work; Tell me
  when nothing moves for; Ask a long task how it is going; When a task does not
  start, try others.
- **Checks before work lands:** Strictness; Tests pass; Tests must cover; Too
  little is covered; Design documents are up to date; Nothing private in the
  text; Full test run; "<n> more checks", which shows all.
- **Models and agents:** Main window; Effort; Design work; Everyday agent work;
  Never used; A separate judge.
- **Coding rules:** Rules in force; Add, loosen or retire a rule; Allow one
  exception.
- **Project:** Usual kind of work; Test command; Send work to the internet by
  itself; Where the queue is kept.
- **Phones and signatures:** Alerts on this phone; Paired phones; Passkeys that
  can sign.

A row is 54 px or more: the name, under it "The other projects: <value>" where
all of them share another value, the value in bold at the right, and the lock
where the setting has one. Keys the boards do not name (:need:`DEC_ADR_045_D8`
lists them all) are in their group behind one row, "<n> more"
(*design reading*).

Boards 6, 7 and 8 · Changing a setting
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **6, a free change.** A sheet: the project, the name, one sentence saying what
  it does; the choices, safest first, each 52 px with a ring, "now" beside the
  current one, and the lock on each that is looser; the box "Change it in all
  five projects"; and once another choice is picked, "Save".
- **7, a critical change.** The same sheet with a looser choice picked: "This
  makes it looser, so it needs your passkey." and "Sign and save". A setting
  that always asks has no choices: "Now: <value>. Every change here asks for
  your passkey."
- **8, your passkey.** "In <project>", the old value struck through, the new one
  at 26 px, then "Your signature is kept with the change. Without it, the new
  value is refused.", "Use my passkey" and "Go back".
- **After it:** "Changed to <value>." and "In <project>, from the next task
  on.", with "Done".

Where signing cannot be offered (plain HTTP, no passkey registered) board 7
says why in place of its button and gives the line for the Mac (*design
reading*, as :need:`DEC_ADR_043_D4` has it for a request).

Boards 9 and 10 · Documents, and search
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **9.** One search field, "Search all five projects". Then two parts, beside
  each other on a Mac: **New since you last looked**, a row per page (the
  project in its colour and when, the title at 18 px, what kind of change: "new
  decision", "decision accepted", "2 points added"); and **All documents**, a
  row per project (its name and how many pages, what they are, what changed
  lately).
- **10.** With something typed, both parts give way to the hits, a row per
  page or book: the project, the title, "<n> places on <m> pages".

Board 11 · Reading a document
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Three columns on a Mac: at the left "All documents" and the chapters, the
current one on ``panel``; in the middle the page, at most 720 px wide; at the
right **Tasks behind this page** (each with how it stands, and "Show it on the
line") and **Your notes**. On a phone they stand under one another, the
chapters behind "All documents".

The page: the project and the part ("Billing, decisions"), the title (30 px on
a phone, 40 on a Mac), "Accepted on <date>. Last changed <when>.", then the
text. Each section's heading has "Leave a note" at its right. While a session
changes the page, a banner on ``panel`` says "A running session is changing this
page: <its task>." with "Show the draft".

**A structure diagram** (:need:`DEC_ADR_045_D11`): "This decision" in yellow
over one frame per group of parts, each frame and its boxes in its layer's
colour. Under it "The nine parts this decision changes. Tap one." A tap
outlines the part in ``pick``, dims the rest, and says "<Part>. 9 of the 18
points in this decision touch it." with "Open its page". The board is drawn by
hand; the build draws it with Cytoscape.js in Archviz's shapes.

Board 12 · A note on one section
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A sheet: "On: <the section>", "Leave a note"; the sentence it is about, quoted
in ``dim``; the field "What is wrong or missing?"; "It becomes an item in
Billing's backlog, with a link back to this section."; "Add to the backlog"
(main) and "Send to the running session". After it: "Your note is in the
backlog." and "The section now shows a mark, and tells you when the work has
landed."

Board 13 · The draft, changes marked
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Board 11 with "Show what has landed" in the banner. New and changed blocks
stand on ``add``; under each run of them, "Marked: new in the draft, not landed
yet." A block the draft takes away is shown struck through (*design reading*:
the board has none).

The light boards
~~~~~~~~~~~~~~~~

Boards 1, 5 and 11 again in the light palette. Nothing but the colours differs.

Questions from agents: boards 14 to 18
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Approved 2026-12-23, as drawn** (ADR-045 :ref:`ruling 24 <adr-045-ruling-24>`),
and not built. They were added to the same canvas page after the others. The
rulings behind them are ADR-045's :ref:`16 to 25 <adr-045-ruling-16>`, the design
:need:`DEC_ADR_045_D18` to :need:`DEC_ADR_045_D23`. They are built together with
the queues.

.. mermaid::

   stateDiagram-v2
       Queues --> Question: Answer on its card, or its stop
       Question --> AskBack: Ask back
       AskBack --> Question: Back to my choice
       Question --> Draw: Photo or drawing
       Draw --> Question: Add to my answer
       Question --> Speak: Speak
       Speak --> Question: Correct it by typing
       Speak --> Written: Yes, that is my answer
       Question --> Later: Later
       Later --> Queues: a time is picked
       Question --> Written: Send my answer
       Written --> Question: Change it, within one minute
       Written --> Queues: Done

**The card** is the one board 1 draws, first of what waits: "**Billing asks:**",
the question, and "Answer". The stop "Asks you" has one action, "Open the
question".

**14 · A question, complete.** A screen of its own, at most 1000 px wide on a Mac.
Top to bottom: "**Billing** asks, 12 minutes ago"; the question as the title (27 px
on a phone, 36 on a Mac); **What this is about**; **Why now**, with what the agent
goes on with; **Your choice**, a card per choice, two beside each other on a Mac,
each with a ring, its title at 18 px, its picture, and what it leads to. Under the
recommended one stands, in ``warn``, "The agent recommends this:" and its reason.
The picked card is outlined in ``pick``. Then **Attached**, a button per thing;
the field "Your own words, if you like", with "Add to a choice, or answer freely";
and the buttons "Send my answer" (main), "Ask back", "Photo or drawing", "Speak"
and "Later". "Send my answer" is ready once a choice is picked or something is
written.

**15 · Ask back.** A sheet headed "The question stays open": what the user asked
and what the agent replied, one under the other, the user's on the right; "Ask
something else" with its field; "Ask" (main) and "Back to my choice". The agent's
reply may repeat its recommendation and ends by leaving the choice to the user.

**16 · Draw on the picture.** A sheet, "On the agent's picture", "Draw what you
mean": the picture with what was drawn and written on it in yellow; "Pen", "Text",
"Undo" and "Take a photo"; "Add to my answer" (main).

**17 · Answer by speaking.** A sheet, "Oracle reads, you speak", "What I
understood": what was read aloud and what was heard; then, in a block of its own,
"I would write down:" over the answer in full at 20 px; "Say “yes”, say it again,
or tap. The agent goes on only after your yes."; "Yes, that is my answer" (main),
"Say it again" and "Correct it by typing".

**18 · Later.** A sheet, "The agent keeps waiting", "Remind me": "In one hour",
"This evening" and "Tomorrow", each with its hour; "Nobody decides for you in the
meantime. invariant starts no other task until you answer." The question stays
among what waits, after those not put off: the same card with its button "Answer",
and "You asked to be reminded this evening." At that hour a notice comes and the
card moves up again.

**After sending:** "Sent to the agent", "Your answer is written down", the answer,
"The agent has it and goes on. The question in its window is closed.", "Done" and
"Change it, within one minute".

**The settings group "Questions to you"** joins board 5 after "Phones and
signatures": Where a question appears (here and in the window, only here, window
first); Questions without enough to decide (sent back, or shown with a mark, which
is locked); Talk to me when everything stands still (after 15 minutes, after an
hour, never); Hours you may be asked aloud.

**Not on the boards** (*design readings*; each is shown to the user on their phone
by the increment that builds it):

- "Listen" before the first sound on board 17, since a phone plays none without a
  tap.
- "The agent has it" is said only once the agent has read the answer; until then
  "Kept. The agent reads it when it is back." where its window is gone.
- "Answered at the Mac", with the words typed there and the choice read in them,
  and "Taken back", with the agent's reason.
- "1 of 3" where several were filed together; a
  question with no choices, which shows the proposed answer in their place; and a
  line under a choice that will ask for a signature.
- Several choices may be taken where the agent allows it, with boxes in place of
  rings.
- Technical ids stand under Technical details at the end of board 14.

Corrected on purpose
~~~~~~~~~~~~~~~~~~~~

Where the build does not follow a board to the letter:

- **Nothing waits.** The boards always have a card. Without one the first
  screen begins "Nothing waits for you.", and Settings and Documents begin with
  one line saying that nothing is asked there and nothing changes by itself
  (guideline 6).
- **One project's screen** (board 4) says it under the name: "Nothing is asked of
  you here. The next task starts by itself when this one is done." When something
  waits, that comes first, with its button or its sentence: "Billing asks you one
  thing. Nothing else starts here until you answer." With nothing running it names
  the case, in the words the Chain screen has today ("As built for ADR-038 ruling 15"
  above, :need:`DEC_ADR_038_D21`):

  - *Starting soon:* "Nothing is asked of you. The next work starts by itself after
    ten quiet minutes."
  - *Waiting for a window:* "Nothing is asked of you. If you leave that window open,
    the queued work waits."
  - *Waiting for a limit,* its hours, its starts for today or the Mac's: "Nothing is
    asked of you. The queued work waits for the hours work may start in here, then
    starts by itself.", and so for the others.
  - *Reopening:* "Nothing is asked of you. The chain reopens the window by itself."
  - *Stuck:* "It waits for you. Until its window is back, this work does not go on and
    no other starts."
  - *Not running:* "It waits for you to start it. Until you do, nothing here runs."
  - *Paused:* "Nothing is asked of you here. Nothing starts until you resume it."

- **A document** (board 11) says it above the text: "Nothing is asked of you here.
  Read it, or leave a note; nothing changes if you do neither."
- **Its draft** (board 13) says it in the banner: "This is a draft. Nothing is asked
  of you: it becomes the document when the session's work lands, and goes if it does
  not."
- **A question** (board 14) says it under the title: "Nothing else starts in Billing
  until you answer." Where several tasks run side by side it names what stands still
  instead: "This task waits for you; the others go on."
- **How old the data is** is said on every screen, and turns to ``bad`` when it
  is stale (:need:`DEC_ADR_008_D6`); the boards leave it out.
- **The counts are links** where a screen for them exists: the landings and the
  leftovers open today's page until the app has theirs. The week's allowance opens
  nothing until its screen has been drawn and approved.
- **"All five projects"** says the number there is.
- **"Weekly allowance it may use"** belongs to the Mac and is the same for every
  project, so it says "On this Mac" and has no box to change it in all.
- **"When a task does not start, try others"** (``oracle.chain.failover``) was first
  drawn as "Reopen a lost window: Once", a wrong name; it and "Hours it may start
  work" have the lock (the note at ADR-045 :ref:`ruling 26 <adr-045-ruling-26>`).
  The three tries to reopen a lost window are no setting (:need:`DEC_ADR_038_D19`).
- **No amounts of tokens or money,** though a sheet has room for them: the
  records are not complete.
- **Ids, commands and paths** are under Technical details at the end of a
  stop's sheet and of a setting's (guideline 5).

Not drawn yet
~~~~~~~~~~~~~

A second round of the mockup draws these, with the user, before any of them is
built (:need:`DEC_ADR_045_D17`, increment 12):

- the signature and its other ways; a session; its conversation; the reviews; a
  landing; the leftovers; a new session; the phone rules. What the sections above
  say those screens hold stays true; the round decides how they look;
- **what "Add a task" opens.** No screen of any kind draws it today. Until it is
  approved the button of board 4 is not drawn, and a task is added at the Mac;
- **the week's allowance.** Until its screen is approved the count is plain text;
- pairing a phone, the list of passkeys, and the list of rules with adding,
  loosening and excepting one.

**What a stop's actions open before then,** so that increment 7 builds nothing
undrawn:

.. list-table::
   :header-rows: 1
   :widths: 46 54

   * - Action
     - Opens
   * - Open the question
     - board 14
   * - Read its design
     - board 11
   * - Change model or effort
     - the choices of boards 6 to 8
   * - Move it
     - up and down in its sheet, the controls the Chain screen has today
       ("8 · Chain" above)
   * - Open the conversation, Show the windows, See what changed, See why it failed
     - today's page, at that session, its leftovers or that landing
   * - every other
     - the confirm sheet, as approved ("3 · Confirm" and "4 · Confirm" above)

Increment plan
--------------

+---+-----------------------+---------------------+---------------------+
| # | Increment             | Session             | Acceptance (from    |
|   |                       |                     | IDEA_027)           |
+===+=======================+=====================+=====================+
| 1 | Plan                  | done                | The decisions are   |
|   |                       |                     | ADR-009's           |
+---+-----------------------+---------------------+---------------------+
| 2 | Mockup, approved      | done                | This page records   |
|   | 2026-10-23            |                     | it                  |
+---+-----------------------+---------------------+---------------------+
| 3 | Plain-language panel: | **shipped**         | First view fits 390 |
|   | ``oracle/panel``, the | (session 80e81a07)  | px and a count      |
|   | groups, strip,        |                     | scrolls to its      |
|   | wording, detail view, |                     | group; no           |
|   | copy, button wording, |                     | default-view string |
|   | no mid-word wrap      |                     | holds a path, argv, |
|   |                       |                     | pid, host UUID or   |
|   |                       |                     | engine state name;  |
|   |                       |                     | each is in          |
|   |                       |                     | Technical details   |
+---+-----------------------+---------------------+---------------------+
| 4 | Home-screen app:      | **shipped**         | Opens standalone    |
|   | manifest, icon,       | (session 80e81a07); | with its icon and   |
|   | standalone, safe      | both iOS checks     | respects safe       |
|   | areas; the two iOS    | verified on an      | areas; still        |
|   | checks of ADR-009 D10 | iPhone 2026-10-25   | refuses an unpaired |
|   |                       |                     | device; loads       |
|   |                       |                     | nothing from        |
|   |                       |                     | another origin      |
+---+-----------------------+---------------------+---------------------+
| 5 | Failure reasons: the  | **shipped**         | A failed action     |
|   | summariser and the    | (session 80e81a07)  | shows one plain     |
|   | result sheet          |                     | sentence; the full  |
|   |                       |                     | output only after   |
|   |                       |                     | "Show full output"  |
+---+-----------------------+---------------------+---------------------+
| — | IDEA_024 (every live  | **shipped**         | their own           |
|   | host's pid) and       | (BUG_078; IDEA_024  | acceptance          |
|   | BUG_078 (true last    | in session          |                     |
|   | activity)             | 53d33984)           |                     |
+---+-----------------------+---------------------+---------------------+
| 6 | Orphan classes and    | **shipped**         | IDEA_025's          |
|   | close host (IDEA_025  | (session d7dfd77d)  | acceptance; refuses |
|   | scope v1): the        |                     | at confirm time on  |
|   | classes, the Close…   |                     | a gone, renamed or  |
|   | pill, the destructive |                     | mismatched pid.     |
|   | sheet,                |                     | IDEA_025's one      |
|   | ``oracle close-host`` |                     | summary line per    |
|   |                       |                     | project in          |
|   |                       |                     | ``oracle list`` and |
|   |                       |                     | the TUI is not      |
|   |                       |                     | built (the web      |
|   |                       |                     | page's leftovers    |
|   |                       |                     | card and screen are |
|   |                       |                     | its summary there)  |
+---+-----------------------+---------------------+---------------------+
| 7 | Clean-up and unstick  | later               | IDEA_017's          |
|   | actions (IDEA_017's   |                     | acceptance; every   |
|   | list)                 |                     | action shows what   |
|   |                       |                     | it runs and         |
|   |                       |                     | destroys, and       |
|   |                       |                     | refuses when its    |
|   |                       |                     | precondition no     |
|   |                       |                     | longer holds        |
+---+-----------------------+---------------------+---------------------+

Every increment keeps: Tailscale only, a paired device token, every action
confirmed first, no path to answer a prompt, auto-refresh with "updated N s
ago" and the stale flag, and every asset inline under the nonce CSP.
ADR-029 (accepted; increment 1, the last message, increment 2, the
conversation, increment 3, sending a message, increment 4, Stop and slash
commands, increment 5, answering a question, and increment 6, answering a
permission prompt, built) changes two of these for its own path, not for
actions, from its increments 3 to 6: a message, an interrupt and a question
answer take one tap with Undo, a permission answer its confirm sheet, and the
page has a path that answers prompts. Its increments are in ADR-029, "Increments".

Open questions
--------------

- **Settled 2026-10-25: the two iOS checks.** On an iPhone the four-tile icon
  appeared on the home screen and the home-screen app kept Safari's pairing,
  so the icon and manifest stay behind the token (ADR-008 D4) and no
  amendment is needed. The "Enter a pairing code" link stays as the way in
  for a device whose app does not share its browser's cookie.
- **"Forget" a gone record.** Not specified by IDEA_025 or IDEA_017. Left
  out until the user asks for it.
- **"Recent".** Settled in increment 3: the events with a recorded time are
  the current host's attention record (the prompt's ``since``, a refusal's and
  a broken hook's ``since``, the turn's ``turn_since``), the session's
  ``plan_touched``, and this device's own actions on the session. A test run
  has no recorded time, so it is not listed. The section is omitted when
  there are none.
