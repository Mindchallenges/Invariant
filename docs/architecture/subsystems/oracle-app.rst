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

**Built, and served beside today's page.** The app is at ``/app/``, behind a button, "New
app", in today's page's header, and its interface at ``/api/v1``. It has the lines, a task's
sheet and its screen, its conversation, questions, sign-offs with who can sign, the library and the settings. Everything else opens today's page at the
right place, until the list in :need:`DEC_ADR_045_D17` is true; then the app takes ``/`` and
today's page goes.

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
           APL["plugins: queues, questions, documents, settings, signing, sessions"]
       end
       subgraph drv["oracle/: the web agent and the features' halves"]
           WEB["web: the listener, the Host, the token"]
           APPAPI["appapi: AppFront"]
           APPFILES["appfiles: the export and its policies"]
           ROUTES["routes: RouteGroup"]
           CONTRACT["contract: /api/v1, declared once"]
           SLOTS["slots: Contribution, the order of the cards"]
           READS["reads: the machine as values"]
           LINES["lineroutes, linescreens, lines, stopkinds, stopsheet"]
           OQ["questions, speech"]
           DOCS["documents: builds, kept, index, routes"]
           OSET["settings, signedruns"]
           OSO["signoffs, signoffwords, signerkeys"]
           CONV["conversations, talkreads, talkwords"]
           TASKS["tasks, taskscreen, taskwords, taskcards"]
           AR["actionroutes, deedwords, stepwords"]
           TODAY["callreads, hostcards, todaycards"]
           WACT["webactions: confirm, run, record"]
           CV["chainview, deeds: what may be done"]
           TALK["talk: Talker, the SessionTalk seam"]
           PANEL["panel: today's page's words"]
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
           CQUEUE["queue"]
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
       WEB -- "today's page" --> PANEL
       WEB --> WACT
       WEB --> CONV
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
       DOCS --> ROUTES
       DOCS -- "runs it, by the project's own Python" --> READER
       CVIEW --> CNEEDS
       OSET --> DSET
       OSET --> CSET
       DSET --> CSET
       DSET --> DSIGN
       OSO --> OSET
       OSO --> SLOTS
       OSO --> READS
       OSO --> ROUTES
       TASKS --> READS
       TASKS --> SLOTS
       TASKS --> ROUTES
       CONV --> TALK
       CONV --> READS
       AR --> WACT
       AR --> CV
       WACT --> CV
       CV --> CQUEUE
       TODAY --> PANEL
       TODAY --> SLOTS
       CLI -. "hands over the route groups and the built files" .-> WEB
       CLI -. "one table, _ORACLE_FEATURES" .-> SLOTS
       CLI -. "the conversation, the steps, the ways, lent" .-> TASKS
       CLI -. "a signature, checked by the page's own desk" .-> SIGNP

One part of the app's half still asks today's page (``oracle/panel``): ``stepwords``, what a step's sheet holds beside
its words. What of a task calls for the user is said in ``callreads``, for the app alone. ``todaycards`` counts what only today's page shows. What each asks moves when that page goes.

How a feature is handed in
--------------------------

``cli/main.py`` holds one table, ``_ORACLE_FEATURES``, from an id to the function that makes
that feature's ``Contribution``: its routes and, where it has them, its cards, its counts,
its actions on a stop and its steps on a task's screen. In order: ``oracle-questions``, ``oracle-queues``,
``oracle-sessions``, ``host``, ``today``, ``oracle-documents``, ``oracle-settings``, ``oracle-signing``. A row also
names the screens a notice may open (:need:`DEC_ADR_045_I14B`). The order decides which
feature has a task's one card where two speak of it. A feature that cannot be made is said in
the web agent's log and left out; today's page and the others are served all the same. What a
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
   * - Inspections, leftovers, adding a task, a new
       conversation, the week's budget, trusted devices, house rules (approved boards:
       :doc:`/architecture/interfaces/oracle-app/index`)
     - today's page
   * - Parallel tracks started from the app (board 28)
     - a line splits where several tasks are under way; none is started beside another
       (:need:`DEC_ADR_046`)
   * - Notes on a page, and from a task to its design (:need:`DEC_ADR_045_I24`)
     - a page can be read, searched and compared
   * - "Change model or effort" for one task, and the alerts as a row of the settings
       (:need:`DEC_ADR_045_I18`)
     - at the Mac, and on today's page
   * - The app's folders in this project's own map of layers
     - ESLint holds the layers of the app
   * - The swap (:need:`DEC_ADR_045_I27`)
     - both pages are served
