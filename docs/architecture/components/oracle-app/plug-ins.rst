The app's plug-ins
==================

Five features are built in, each a folder under ``oracle-app/src/plugins/`` and a line in
``registry.ts``, and each with a half in the engine. A plug-in taken out takes its tab, its
screens and its address with it (:doc:`building`).

.. mermaid::

   flowchart LR
       Q["queues: Lines"] -- "/lines, /line, /stops, /stop" --> LR["oracle/lineroutes"]
       QU["questions"] -- "/questions" --> OQ["oracle/questions"]
       D["documents: Library"] -- "/documents" --> OD["oracle/documents"]
       S["settings: Settings"] -- "/settings, /setting" --> OS["oracle/settings"]
       SG["signing"] -- "/signing" --> SO["oracle/signoffs"]
       H["the host's action sheet"] -- "/confirm, /act, /job" --> AR["oracle/actionroutes"]
       N["no screen yet"] -. "/conversation" .-> OC["oracle/conversations"]

.. comp:: ``plugins/queues``
   :id: COMP_APP_QUEUES
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_LINEROUTES

   **Owns:** ``oracle-queues``: the tab "Lines" with the front screen, one project's screen
   (``project``) and a stop's sheet over both (:need:`DEC_ADR_045_I6`,
   :need:`DEC_ADR_045_I7`). A line is a list the browser scrolls; ``entities/geometry.ts`` is
   the arithmetic left over, ``kept.ts`` joins the newest answer with what was loaded around
   it, ``tracks.ts`` splits the line where several tasks are under way. What was read
   outlives its screen while the page is open.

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
   :uses: COMP_APP_SDK, COMP_ORACLE_DOCUMENTS_ROUTES, COMP_APP_DRAWING_FRAME

   **Owns:** ``oracle-documents``: the tab "Library", its first screen with the search, and
   ``page`` (:need:`DEC_ADR_045_I21` to :need:`DEC_ADR_045_I23`). ``ui/tree`` has one
   component a kind, in a table, and a kind it does not know shows its text.
   ``entities/parts.ts`` holds the run of parts on the screen, twelve at most;
   ``placing.ts`` says where the boxes of a structure drawing stand, which Cytoscape.js draws.

   **Never does:** set markup from a string.

.. comp:: ``plugins/settings``
   :id: COMP_APP_SETTINGS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_SDK, COMP_ORACLE_SETTINGS

   **Owns:** ``oracle-settings``: the tab "Settings", every setting of one project and of this
   Mac, and one setting's sheet (:need:`DEC_ADR_045_I18`). ``use-cases/changing.ts`` holds what is
   picked, which outlives a reload of the page, and asks the host's change for a plan with
   each pick and each pause in typing; saving, the passkey and following it to its end are
   the host's (:need:`COMP_APP_USE_CASES`), over this feature's routes.

   **Never does:** know which way is looser, or send a command.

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
   routes. ``use-cases/newest.ts`` keeps an older read from covering a newer answer.

   **Never does:** word what is signed, or what follows; decide who may approve a passkey; ask for
   a passkey outside the tap.

What a use case of these hands its screens (``Looking``, ``Reading``, ``Asking``, ``Spots``,
``Answering``, ``Drawing``, ``Speaking``, ``Changing``, ``Listing``, ``Deciding``, ``KeyRing``, ``Making``,
``Removing``, ``Newest``) names no pattern: it is the
state of one thing on the screen with what may be done to it, made in one place. What a
plug-in wants of the browser beyond the host's is a port of its own, an Adapter's
(``patterns.rst#gof.adapter``): the Library's ``Steps`` and ``Front``, and the questions' three.

Not in the app yet: a task, its conversation, inspections, leftovers, adding a
task, the week's budget, trusted devices and house rules. Their boards are approved
(:doc:`/architecture/interfaces/oracle-app/index`), and today's page has them until then.

On the project's map
--------------------

The five are plug-ins of ``docs/guidelines/ruleset.yaml`` (:need:`DEC_ADR_045_I4B`), each with
its folder here and its half in the engine, beside the command line's groups:

.. list-table::
   :header-rows: 1
   :widths: 24 42 34

   * - Id
     - Its modules under ``src/invariant/oracle/``
     - The one the command line imports
   * - ``oracle-queues``
     - ``lines``, ``linecards``, ``linehalts``, ``lineroutes``, ``linescreens``, ``linewords``,
       ``stopkinds``, ``stopsheet``
     - ``lineroutes``
   * - ``oracle-documents``
     - ``documents/``
     - ``documents/feature``
   * - ``oracle-settings``
     - ``settings``
     - ``settings``
   * - ``oracle-questions``
     - ``questions``
     - ``questions``
   * - ``oracle-signing``
     - ``signoffs``, ``signoffwords``, ``signerkeys``
     - ``signoffs``

``registry.ts`` is a composition root and one of the two presence registries; ``cli/main.py`` is
the other of both. What a plug-in may import of the host is ``host.sdk.surface``: ``src/sdk``, the
three files its tests stand on (``tests/a-host.ts``, ``a-screen.tsx``, ``hand-clock.ts``), and a
list of the engine's modules, file by file. An import past it is a finding at the landing. A new
feature owes its entry on the map, its line in the registry, a test beside its ``index.ts`` and
its removal runs, ``absent`` and ``locked``
(``tests/test_plugin_removal.py``): the engine without its modules still makes every other
feature, and the app without its folder still builds.
