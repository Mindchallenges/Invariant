How the page is built
=====================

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
