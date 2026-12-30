The oracle's app
================

.. sub:: The oracle's app
   :id: SUB_ORACLE_APP
   :part_of: SYS_INVARIANT
   :uses: SUB_ORACLE, SUB_SHIPPED_DATA

   ``oracle-app/``: what the oracle shows in a browser, a second language in this repository
   (:need:`DEC_ADR_045`). It is a Next.js app whose static export is kept in
   ``src/invariant/data/oracle_app/`` and served by ``oracle/web``. It shows what the engine
   says and asks for what the engine allows; it reads no project, runs no command and holds
   no rule. The Python engine stays the only part that reads and changes projects
   (:need:`DEC_ADR_045_D1`), and no Node runs on the Mac.

**Built, and served at the front.** The app is at ``/`` and its interface at ``/api/v1``. The old page, which the code calls
today's page, stays whole at ``/old``, behind the button "Old page" in the app's header, with a button back (:ref:`ruling 49 <adr-045-ruling-49>`). The app has the lines, a task's
sheet and its screen, its conversation, a new one, questions, sign-offs with who can sign, the library with the user's notes, the settings, the house rules, the trusted devices, what the agents found on landed work, what is left over and the week's budget. Nothing of it
leads to the old page but that button. The old page is deleted on a new word of the user, once the app is proven on their phone (:need:`DEC_ADR_045_I27C`).

What calls what
---------------

The parts of the app and the engine's halves of its features. Every arrow is an import, but
the ones the words say otherwise of:

.. mermaid::

   graph TD
       subgraph app["oracle-app/: the browser"]
           AUI["ui, app: the frame, the parts, the composition"]
           AUC["use-cases: ports, polls, actions, a passkey"]
           AAD["adapters: the one client, the browser"]
           AEN["entities: values, the contract's types"]
           ASDK["sdk: what a plug-in is lent"]
           APL["plugins: queues, questions, documents, settings, signing, sessions, reviews"]
       end
       subgraph drv["oracle/: the web agent and the features' halves"]
           WEB["web: the listener, the Host, the token"]
           APPAPI["appapi: AppFront"]
           APPFILES["appfiles: the export and its policies"]
           ROUTES["routes: RouteGroup"]
           CONTRACT["contract: /api/v1, declared once"]
           SLOTS["slots: Contribution, the order of the cards"]
           READS["reads: the machine as values"]
           LINES["lineroutes, linescreens, lines, stopkinds, stopsheet, budget, adding"]
           OQ["questions, speech"]
           DOCS["documents: builds, kept, index, routes, notes, notebook, tasks"]
           OSET["settings, settingturns, taskmodel, ownalerts, rulebook, rulewords, phones"]
           SRUN["signedruns: a change, from its turn to its end"]
           OSO["signoffs, signoffwords, signerkeys"]
           TASKS["tasks, taskscreen, taskwords, taskcards, leftovers, newtalk"]
           INSP["inspections"]
           CONV["conversations, talkwords"]
           TREADS["talkreads: one read of a conversation"]
           AR["actionroutes, deedwords, stepwords"]
           CALLS["callreads, hostcards"]
           WACT["webactions: confirm, run, record"]
           REV["reviews, reviewactions: the landings, and sending a finding back"]
           CV["chainview, deeds: what may be done"]
           TALK["talk: Talker, the SessionTalk seam"]
           PANEL["panel, webpage: the old page, at /old"]
           DOOR["frontdoor: what stands before the app"]
           SHEETS["sheets: what a command is on a sheet"]
           SCAN["scan, signals"]
           HIST["history"]
           CHN["chain: what starts next, and why not"]
           SIGNP["signing: SigningPage"]
       end
       subgraph use["domains/"]
           DQ["questions"]
           DSET["settings, settingplaces, settingread, settingsigned, macsettings"]
           DDOCS["docs"]
           DSIGN["signing"]
           DWORK["workitem"]
       end
       subgraph ent["core/"]
           CQ["questions, questiondraft, questionstore, spoken, pictures, plainwords"]
           CSET["settings and its parts, inplace, accepted"]
           CVIEW["needviews"]
           CNEEDS["needs"]
           CQUEUE["queue, suggestions"]
       end
       DATA["data/oracle_app: the built files"]
       READER["data/docs_reader: the driver"]
       CLI["cli: puts all of it together"]
       APL --> ASDK
       ASDK --> AUI
       ASDK --> AUC
       ASDK --> AAD
       AUI -- "app/ alone takes the registry" --> APL
       AUI --> AAD
       AUI --> AUC
       AAD --> AUC
       AUC --> AEN
       AAD -- "HTTPS alone, no import: /api/v1" --> WEB
       WEB --> APPAPI
       APPAPI --> APPFILES
       APPAPI --> ROUTES
       APPAPI --> CONTRACT
       ROUTES --> CONTRACT
       APPFILES --> DATA
       CONTRACT -- "writes the schemas the app's types are made from" --> AEN
       WEB -- "the old page" --> PANEL
       WEB --> DOOR
       PANEL --> DOOR
       PANEL --> SHEETS
       AR -- "stepwords" --> SHEETS
       WACT --> SHEETS
       WEB --> WACT
       WEB --> TREADS
       SLOTS --> READS
       READS --> SCAN
       READS --> HIST
       READS --> CHN
       READS --> CQUEUE
       READS --> DWORK
       LINES --> READS
       LINES --> SLOTS
       LINES --> ROUTES
       OQ --> DQ
       OQ --> CQ
       OQ --> SLOTS
       DQ --> CQ
       DOCS --> DDOCS
       DOCS --> CVIEW
       DOCS --> READS
       DOCS -- "a note to an agent" --> TREADS
       DOCS -- "and sends it" --> TALK
       DOCS --> ROUTES
       DOCS -- "runs it, by the project's own Python" --> READER
       CVIEW --> CNEEDS
       OSET --> DSET
       OSET --> CSET
       OSET --> READS
       OSET --> SLOTS
       OSET --> ROUTES
       DSET --> CSET
       DSET --> DSIGN
       OSO --> SRUN
       OSET --> SRUN
       SRUN --> ROUTES
       LINES -- "adding" --> SRUN
       TASKS -- "newtalk" --> SRUN
       OSO --> SLOTS
       OSO --> READS
       OSO --> ROUTES
       TASKS --> READS
       TASKS --> SLOTS
       TASKS --> ROUTES
       TASKS --> CONV
       CONV --> TREADS
       CONV --> TALK
       CONV --> READS
       CONV --> ROUTES
       TREADS --> TALK
       TREADS --> SCAN
       TREADS -- "callreads" --> CALLS
       AR --> WACT
       AR --> CV
       AR --> REV
       WACT --> REV
       WACT --> CV
       CV --> CQUEUE
       CALLS --> SLOTS
       INSP --> READS
       INSP --> SLOTS
       INSP --> ROUTES
       CLI -. "hands over the route groups and the built files" .-> WEB
       CLI -. "one table, _ORACLE_FEATURES" .-> SLOTS
       CLI -. "the talker, the steps, the ways, the models and what the Mac would open, lent" .-> TASKS
       CLI -. "the reads of the landings, lent" .-> INSP
       CLI -. "the line, a scan, a project's course, lent" .-> DOCS
       CLI -. "a signature, checked by the page's own desk" .-> SIGNP

What a step's sheet holds beside its words is ``oracle/sheets``', which both pages ask, and what stands before the app is ``oracle/frontdoor``'s (:need:`DEC_ADR_045_I27B`), so nothing of the app asks today's page. What of a task calls for the user is said in ``callreads``, for the app alone.

How a feature is handed in
--------------------------

``cli/main.py`` holds one table, ``_ORACLE_FEATURES``, from an id to the function that makes
that feature's ``Contribution``: its routes and, where it has them, its cards, its counts,
its actions on a stop and its steps on a task's screen. In order: ``oracle-questions``, ``oracle-queues``,
``oracle-sessions``, ``host``, ``oracle-reviews``, ``oracle-documents``, ``oracle-settings``, ``oracle-signing``. A row also
names the screens a notice may open (:need:`DEC_ADR_045_I14B`). The order decides which
feature has a task's one card where two speak of it. A feature that cannot be made is said in
the web agent's log and left out; the old page and the others are served all the same. What a
feature does in the background is part of what it hands in, and what ``doctor`` says of it stands
in the same row of the table, so without its row nothing of it is asked for. The
host's own group, ``actions``, stands beside them, since every feature's actions are confirmed
there. The browser's half of a feature is a line in ``src/plugins/registry.ts``.
Of each feature the table imports one module, its entry on the map of plug-ins
(:doc:`/architecture/components/oracle-app/plug-ins`).

Who asks what of whom
---------------------

.. mermaid::

   sequenceDiagram
       participant B as The app in a browser
       participant W as oracle/web
       participant F as AppFront
       participant G as A feature's group
       B->>W: GET /api/v1/lines, with its cookie
       W->>W: is the Host ours, is the device paired?
       alt it is not
           W-->>B: 421 or 401, naming neither build nor route
       else it is
           W->>F: the request
           F->>F: for a POST: our own page, within its cap, as declared?
           F->>G: the call
           G-->>F: data, a file, or one sentence why not
           F-->>B: the envelope: api, build, boot, data or error
       end
       B->>B: another build than mine? load again once nothing is typed

What waits
----------

.. list-table::
   :header-rows: 1
   :widths: 46 54

   * - What
     - Until then
   * - Parallel tracks started from the app (board 28, increment 28 of :need:`DEC_ADR_045`)
     - a line splits where several tasks are under way; a batch is started at the Mac
       (:need:`DEC_ADR_046`)
   * - The app's folders in this project's own map of layers
     - ESLint holds the layers of the app
   * - The deletion of the old page (:need:`DEC_ADR_045_I27C`)
     - both pages are served. What the old one can do is held against the app by ``tests/oracle_parity`` (:need:`DEC_ADR_045_I27B`)
