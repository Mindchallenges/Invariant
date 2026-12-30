The app's plug-ins
==================

Seven features are built in, each a folder under ``oracle-app/src/plugins/`` and a line in
``registry.ts``, and each with a half in the engine. A plug-in taken out takes its tab, its
screens and its address with it (:doc:`building`).

.. mermaid::

   flowchart LR
       Q["queues: Lines"] -- "/lines, /line, /stops, /stop, /suggestions, /budget, /adding" --> LR["oracle/lineroutes"]
       QU["questions"] -- "/questions" --> OQ["oracle/questions"]
       D["documents: Library"] -- "/documents, /notes" --> OD["oracle/documents"]
       S["settings: Settings"] -- "/settings, /setting, /alerts, /rulebook, /devices" --> OS["oracle/settings"]
       SG["signing"] -- "/signing" --> SO["oracle/signoffs"]
       H["the host's action sheet"] -- "/confirm, /act, /job" --> AR["oracle/actionroutes"]
       SE["sessions"] -- "/task, /leftovers, /conversation/new" --> OT["oracle/tasks"]
       RV["reviews"] -- "/inspections, /landing" --> OI["oracle/inspections"]
       SE -- "/conversation: read, sent to, answered" --> OC["oracle/conversations"]

.. comp:: ``plugins/queues``
   :id: COMP_APP_QUEUES
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_LINEROUTES

   **Owns:** ``oracle-queues``: the tab "Lines" with the front screen, one project's screen
   (``project``), the list of its suggestions (``suggestions``, :need:`DEC_ADR_045_B287`), the week's budget (``budget``, :need:`DEC_ADR_045_I26B`), whose bar is a drawing of two numbers, the sheet that adds a task (:need:`DEC_ADR_045_I26C`), a button and a place for the sheets other features have there (``projectSheets``), and a stop's sheet over all of these but the budget (:need:`DEC_ADR_045_I6`,
   :need:`DEC_ADR_045_I7`). A line is a list the browser scrolls; ``entities/geometry.ts`` is
   the arithmetic left over, ``kept.ts`` joins the newest answer with what was loaded around
   it, ``tracks.ts`` splits the line where several tasks are under way. What a reader did there outlives the screen while the page is open: the open folds, where each line was scrolled to and how far it was loaded.
   What was read is the host's to remember, with what was loaded around it.

   **Never does:** decide what a stop is, or word it: marks and controls are its own.

.. comp:: ``plugins/questions``
   :id: COMP_APP_QUESTIONS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_QUESTIONS

   **Owns:** ``oracle-questions``: one screen, ``question``, with no tab
   (:need:`DEC_ADR_045_I9` to :need:`DEC_ADR_045_I11`). What is picked and typed lives in
   ``use-cases/answering.ts``, and no answer from the Mac touches it. A photo is drawn anew in
   the browser, upright and at most 2048 pixels long; a drawing is strokes and words in parts
   of the picture (``entities/marks.ts``); a recording becomes plain sound before it is sent;
   a question is read aloud only by a voice that is on the device. What it wants of the
   browser are three ports of its own, each an Adapter's (``patterns.rst#gof.adapter``):
   ``Pictures``, ``Voice`` and ``Recorder``. An address that names no question leads to the
   lines, in this one's place: what waits stands there.

   **Never does:** send an answer without a tap or a whole "yes"; keep a sound.

.. comp:: ``plugins/documents``
   :id: COMP_APP_DOCUMENTS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_DOCUMENTS_ROUTES, COMP_ORACLE_DOCUMENTS_NOTES, COMP_ORACLE_DOCUMENTS_TASKS, COMP_APP_DRAWING_FRAME

   **Owns:** ``oracle-documents``: the tab "Library", its first screen with the search, and
   ``page`` (:need:`DEC_ADR_045_I21` to :need:`DEC_ADR_045_I23`). ``ui/tree`` has one
   component a kind, in a table, and a kind it does not know shows its text.
   ``entities/parts.ts`` holds the run of parts on the screen, twelve at most;
   ``placing.ts`` says where the boxes of a structure drawing stand, which Cytoscape.js draws.
   Beside a page stand the user's notes and the tasks behind it (:need:`DEC_ADR_045_I24B`,
   :doc:`/architecture/interfaces/oracle-app/notes`): ``use-cases/notes.ts`` reads both, ``noting.ts`` is
   one note on its sheet, which outlives a refusal and a reload and is the same note however
   often it is sent.

   **Never does:** set markup from a string; say how a note stands, or whom it can be sent to.

.. comp:: ``plugins/settings``
   :id: COMP_APP_SETTINGS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_SETTINGS

   **Owns:** ``oracle-settings``: the tab "Settings", every setting of one project and of this
   Mac, one setting's sheet (:need:`DEC_ADR_045_I18`), the alerts of the device in hand with their sheet, and the screen ``model``
   (``?stop=``), with no tab: a waiting task's model and effort (:need:`DEC_ADR_045_I18B`). Without a tab too: ``rules``
   (``?project=``) and ``rule`` (``?project=&id=``), a project's house rules, and ``devices``, the trusted devices (:need:`DEC_ADR_045_I19B`). ``use-cases/drafting.ts`` holds what is
   picked, which outlives a reload of the page, and asks the host's change for a plan with
   each pick; saving, the passkey and following it to its end are
   the host's (:need:`COMP_APP_USE_CASES`), over the routes in ``use-cases/steps.ts``. ``use-cases/changing.ts`` is that for one setting, where a
   pause in typing asks too, and ``use-cases/choosing.ts`` for the two lists of a task, over one plan. ``use-cases/alerting.ts`` turns the
   alerts on and off: what the browser has to do for it is a port of its own, ``BrowserAlerts``, filled in ``adapters/alerts.ts``.
   ``use-cases/house.ts`` reads the list and one rule; ``ruling.ts`` is what is filled in on a sheet of one act, which outlives a refusal and a reload, over ``drafting.ts`` like the
   others. ``use-cases/devices.ts`` reads the devices and takes a permission back; ``trusting.ts`` asks for one more and follows its code, which it holds in memory
   alone and drops with the sheet; ``removing.ts`` takes one out, and for the one in the hand takes the Mac's "not trusted" as done.

   **Never does:** know which way is looser, or send a command; keep a code or a link; word what a rule asks or why it cannot be changed.

.. comp:: ``plugins/signing``
   :id: COMP_APP_SIGNING
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_SIGNOFFS

   **Owns:** ``oracle-signing``: the screens ``signoff`` (``?id=``) and ``signers``, with no tab
   (:need:`DEC_ADR_045_I13`). ``use-cases/deciding.ts`` is one request and the one answer to it: a
   signature, a no, or another way. What is typed lives there and is kept until it is sent; an
   answer nobody confirmed is looked for and never sent a second time. ``use-cases/signers.ts``
   approves a waiting passkey or drops it; ``making.ts`` holds what a browser needs to make one
   ready before the tap, renewed before it runs out; ``removing.ts`` hands the host's change its
   routes. ``use-cases/newest.ts`` keeps an older read from covering a newer answer, and knows
   whether the Mac has said it since the screen was opened: nothing is sent to a waiting passkey before that (:need:`DEC_ADR_050_D10`).

   **Never does:** word what is signed, or what follows; decide who may approve a passkey; ask for
   a passkey outside the tap.

.. comp:: ``plugins/sessions``
   :id: COMP_APP_SESSIONS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_TASKS, COMP_ORACLE_CONVERSATIONS, COMP_ORACLE_LEFTOVERS, COMP_ORACLE_NEWTALK

   **Owns:** ``oracle-sessions``: the screens ``task`` (``?key=``), ``conversation`` (``?of=``) and ``leftovers``, with no tab
   (:need:`DEC_ADR_045_I14`, :need:`DEC_ADR_045_I15`, :need:`DEC_ADR_045_I26B`), and the sheet on a project's screen that opens a conversation (:need:`DEC_ADR_045_I26D`): ``use-cases/opening.ts``, over the host's change, which looks for the conversation once it was opened. ``use-cases/exchange.ts`` is one conversation as the Mac
   has it: every read of it and everything sent to it on a screen goes through this one, one at a time, since each
   read ends the turn of the one before; what nobody answered it looks for and never sends again.
   ``use-cases/talking.ts`` is what the user reads, types, picks and sends there; ``allowing.ts`` one choice of a
   permission, asked about and then given; ``telling.ts`` which way past which rule is told about one task.
   ``handing.ts`` takes a sending from the task's screen to the conversation's. ``presence.ts`` is whether somebody looks at the
   screen, once for all of it: whoever reads rests while nobody does, and after a minute lets go of every text
   (:need:`DEC_ADR_029_D24`, :need:`DEC_ADR_029_D30`). As pure functions in
   ``entities/``: ``said.ts`` reads an agent's reply into a tree, ``talk.ts`` joins what is new to what is there,
   ``mine.ts`` says where what was sent stands and what became of it, ``answers.ts`` what is picked,
   ``folding.ts`` what of the head and the foot is open, ``slash.ts`` which commands a slash lists, ``told.ts`` and ``task.ts``
   what is told about a task. A task's steps go through the host's action sheet. Of the browser it wants two things more: whether the page is in view, its port ``Sight``, and what scrolls, ``Scroller``.
   ``ui/reading.ts`` keeps the page where its reader is.

   **Never does:** keep what was said; draw a reply as markup, or make a link of it; word what the agent is told, or
   what stops a task; decide which ways or choices there are; send anything a second time by itself.

.. comp:: ``plugins/reviews``
   :id: COMP_APP_REVIEWS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_INSPECTIONS

   **Owns:** ``oracle-reviews``: the screens ``inspections`` and ``landing`` (``?id=``), with no tab (:need:`DEC_ADR_045_I26B`). ``use-cases/inspecting.ts`` reads the list and
   ``use-cases/landing.ts`` one landing, with what is typed about which finding (``entities/disagreeing.ts``): it lives there alone, outlives a refusal and an older answer, and goes once that finding was sent back.
   Sending it is the host's action sheet, with the note.

   **Never does:** keep a note where a reload finds it; decide which finding can be sent back, or word one.

What a use case of these hands its screens (``Looking``, ``Reading``, ``NotesHere``, ``Noting``, ``Behind``, ``Asking``, ``Spots``,
``Answering``, ``Drawing``, ``Speaking``, ``Drafting``, ``Changing``, ``Choosing``, ``Alerting``, ``House``, ``Ruling``, ``Devices``, ``Trusting``, ``Listing``, ``Deciding``, ``KeyRing``, ``Making``,
``Removing``, ``Newest``, ``Telling``, ``Talking``, ``Allowing``, ``Exchange``, ``Handing``, ``Inspecting``, ``LandingRead``, ``LeftBehind``, ``Budgeting``, ``Suggesting``, ``AddingOne``, ``OpeningOne``) names no pattern: it is the
state of one thing on the screen with what may be done to it, made in one place. What a
plug-in wants of the browser beyond the host's is a port of its own, an Adapter's
(``patterns.rst#gof.adapter``): the Library's ``Steps`` and ``Front``, the conversation's ``Sight``, the settings' ``BrowserAlerts``, and the questions' three. ``Scroller`` (``ui/reading.ts``) is an Adapter
too, with two entries: the page itself, which a browser asks and moves in one way, and a box of its own on a Mac, in another.

Of what else a conversation brings:

- ``Presence`` is the subject of an Observer (``patterns.rst#gof.observer``): it says that nobody looks, that all texts are
  to go, and that somebody is back, and does not know who listens.
- ``Talk``, ``Mine``, ``Laid``, ``Picked``, ``Outgoing``, ``Open`` and a reply's ``Block`` are value objects
  (``patterns.rst#domain.value-object``).
- ``EdgeRoom`` (``ui/Edge.tsx``) names no pattern: it answers one question, how much of its room an edge leaves free.
- ``Sends``, what a sender tells the exchange, names none: it is two functions that go with one call. Nor does ``Exchanges``: a function
  that gives each conversation of a screen its one exchange.

Not in the app yet: parallel tracks switched on from it (:doc:`/architecture/interfaces/oracle-app/parallel-tracks`), an increment of its own.

On the project's map
--------------------

The seven are plug-ins of ``docs/guidelines/ruleset.yaml`` (:need:`DEC_ADR_045_I4B`), each with
its folder here and its half in the engine, beside the command line's groups:

.. list-table::
   :header-rows: 1
   :widths: 24 42 34

   * - Id
     - Its modules under ``src/invariant/oracle/``
     - The one the command line imports
   * - ``oracle-queues``
     - ``lines``, ``linecards``, ``linehalts``, ``lineroutes``, ``linescreens``, ``linewords``,
       ``stopkinds``, ``stopsheet``, ``budget``, ``adding``
     - ``lineroutes``
   * - ``oracle-documents``
     - ``documents/``
     - ``documents/feature``
   * - ``oracle-settings``
     - ``settings``, ``settingturns``, ``taskmodel``, ``ownalerts``, ``rulebook``, ``rulewords``, ``phones``
     - ``settings``
   * - ``oracle-questions``
     - ``questions``
     - ``questions``
   * - ``oracle-signing``
     - ``signoffs``, ``signoffwords``, ``signerkeys``
     - ``signoffs``
   * - ``oracle-sessions``
     - ``tasks``, ``taskscreen``, ``taskwords``, ``taskcards``, ``leftovers``, ``newtalk``, ``conversations``, ``talkwords``
     - ``tasks``
   * - ``oracle-reviews``
     - ``inspections``
     - ``inspections``

``registry.ts`` is a composition root and one of the two presence registries; ``cli/main.py`` is
the other of both. What a plug-in may import of the host is ``host.sdk.surface``: ``src/sdk``, the
three files its tests stand on (``tests/a-host.ts``, ``a-screen.tsx``, ``hand-clock.ts``), and a
list of the engine's modules, file by file, each of which the user was asked for
(:ref:`ruling 40 <adr-045-ruling-40>`, :ref:`ruling 42 <adr-045-ruling-42>`). An import past it is a
finding at the landing. A new feature owes its entry on the map, its line in the registry, a test
beside its ``index.ts`` and its removal runs, ``absent`` and ``locked``
(``tests/test_plugin_removal.py``): the engine without its modules still makes every other
feature, and the app without its folder still builds.
