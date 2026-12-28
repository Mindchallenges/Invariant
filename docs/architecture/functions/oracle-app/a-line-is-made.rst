A line is made
==============

.. func:: A line is made
   :id: FUNC_APP_LINE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_LINES, COMP_ORACLE_SLOTS, COMP_APP_QUEUES
   :decided_by: DEC_ADR_045_D3, DEC_ADR_045_I5, DEC_ADR_045_I6, DEC_ADR_045_I7

   Every project's tasks become one line of stops around now, with what waits for the user
   above it, true to what the machine says at that moment.

.. mermaid::

   flowchart TD
       SCAN["the scan's rows"] --> R["oracle/reads: one moment, as values"]
       CV["chainview: the queue, the ledger, what may be done"] --> R
       HIST["history: when each start ended"] --> R
       ITEMS["the backlog's titles"] --> R
       R --> K["stopkinds: the first kind that holds"]
       K --> F["lines: neighbours with one cause fold, the rest is counted"]
       R --> C["every feature's cards"]
       C --> S["slots: order, one a session, alike ones fold"]
       F --> API["GET /api/v1/lines, made with the read"]
       S --> API
       API --> P["plugins/queues: a list the browser scrolls"]
       P -- "a stop is tapped" --> SHEET["GET /stop: how it stands, what may be done"]
       SHEET -- "a button" --> CONF["/confirm, then /act, then /job"]

Step by step
------------

1. **The machine is read once** for every device and route, ahead of who asks for it (:doc:`a-tap-finds-its-answer-ready`), and
   anew once something was sent from the app or an action has ended. A task goes by a title in plain words and never by an id; a project that cannot
   be read keeps its place and says why.
2. **Each task and each open session is judged** by the first entry of ``KINDS`` that holds.
   A followed job is "under way" only with a window that is open or opening. One whose
   window is gone says so from the first read that sees it: it reopens by itself while a try
   is due, else it is the user's call. A task behind one that can never start can never
   start either, and names the first cause.
3. **Neighbours of one kind and one cause are one stop.** Then eight each way of now are drawn,
   twenty on one project's screen, and the rest is a count that loads twenty more at a tap.
   Finished tasks stand by when they ended: that is what ``oracle/history`` is for, since the
   ledger forgets all but a hundred.
4. **What waits is one list,** made here and not in the browser, from every feature's cards.
   A card that neither acts nor says where to is left out. Nothing somebody waits on ever
   folds. "No calls for you." is said only where no line says "Your call" either.
5. **In the browser** the line opens at now, and a new answer moves it only while the reader
   is at now. What was loaded stays; when the engine no longer knows the last stop, the line
   shows its middle again and the reader stays at the nearest stop they saw.

A stop's actions
----------------

The sheet asks ``/stop`` every five seconds and draws what ``chainview`` offers, in the order
of the kind's entry. A tap asks ``/confirm``, which plans the action from a fresh read and
gives a nonce, good once and for two minutes; ``/act`` plans it again and refuses when
anything moved; ``/job`` is asked until it is done. The command it runs names the queue as the
sheet saw it (``--if-unchanged``), so an entry that moved, started or was edited in between is
refused by the command too. Each action leaves its start and its end in the audit, as on
today's page.

When it goes wrong
------------------

- The Mac does not answer: the lines stay, with their age, and are asked for again, less and
  less often, a minute apart at most.
- A project's queue or ledger cannot be read: its line says where, and offers nothing.
- An action was refused because the state moved: "The line changed since you looked. Nothing
  was done."
- The history file cannot be written: a finished task then says no day, and nothing else is
  lost.
