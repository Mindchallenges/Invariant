The lines
=========

The engine's half of the plug-in ``oracle-queues``: every project as a line of tasks, one
stop's sheet and the cards of what waits on a line (:need:`DEC_ADR_045_D3`,
:need:`DEC_ADR_045_I5`, :need:`DEC_ADR_045_I7`). All of it is pure functions over
:need:`COMP_ORACLE_READS`. The week's budget has a page of its own (:doc:`the-week-s-budget`). So has a new task (:doc:`adding`).
What the screens look like is :doc:`/architecture/interfaces/oracle-app/line`; how a line is made, step by step,
:doc:`/architecture/functions/oracle-app/a-line-is-made`.

.. comp:: ``oracle/stopkinds``
   :id: COMP_ORACLE_STOPKINDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_LINEHALTS, COMP_ORACLE_LINEWORDS

   **Owns:** what each task and each open session is, right now. ``KINDS`` is one table,
   asked in its order, and the first that holds decides: ``asks``, ``reopening``, ``stuck``,
   ``running``, ``quiet``, ``offer``, ``never``, ``held``, ``waits``, ``ready``, ``failed``,
   ``finished``. A suggestion is one before what it waits for is asked (:need:`DEC_ADR_045_B287`). An entry also says how the stop stands, what that means, what comes if
   nothing is done, and which actions belong to it in which order, another feature's among them where it has
   its place (``model``, the settings'). ``asks`` is every stop that calls, by what calls
   (``Session.calls``) or by a sign-off that waits; one that is only silent says for how long
   (:need:`DEC_ADR_045_I15B`). "Under way" needs a window
   the scan sees open, or one that is opening.

   **Never does:** claim what cannot be told: that is said to be so.

.. comp:: ``oracle/linehalts``
   :id: COMP_ORACLE_LINEHALTS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_CONTRACT

   **Owns:** what a project waits for where nothing runs in it. ``HALTS`` has one entry for
   each thing that keeps the next task from starting: the user's pause, a circle of waits,
   the week's budget, too little free space on the Mac (:need:`DEC_ADR_051_D8`), settings of the user's own that cannot be checked, one of them that was loosened with nobody's word, starts
   that did not come up, a batch that stopped starting, a task that has landed and whose conversation is not over (not while tasks run side by side), an open window, a limit, or the ten quiet minutes. An entry says it
   four times, for the line, the next task's stop, its sheet and the project's screen; and one
   that only the user ends names the kind of its card in ``calls``. ``said_of`` is the entry a
   project's line speaks of, ``call_of`` the same where it is the user's call. The budget, the space and a
   loosened setting hold every line of the Mac (``everywhere``), while a task is under way too:
   ``halt_after`` is the one the next task will meet. ``comes`` puts what keeps every task here
   from starting by itself (``keeps``: a pause, a circle, failed starts, the budget, the space, a loosened
   setting) in the place of a sentence that promises a start: whoever says when a task starts
   asks there. What it says there is true of any task, so it is in the negative form. Only the next task's own entry may promise more: ``only`` (``Promise``, ``patterns.rst#domain.value-object``) is what a halt says under it and on its sheet where it is all that task waits for
   (``waits_only_for``), as the space does (:need:`DEC_ADR_051_I1`). The space keeps only what starts by itself (``itself``), so where the next task is started by the user alone, the line, that stop and the project's screen say nothing of it.

   A pause, a circle and a batch that stopped are there while a task is under way too (``beside``).
   In a batch the next task is the one its walk names, or none (:need:`DEC_ADR_046_I8`).

   **Never does:** decide whether anything starts (``oracle/chain`` does).

.. comp:: ``oracle/lines``
   :id: COMP_ORACLE_LINES
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_STOPKINDS, COMP_ORACLE_LINEHALTS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_CONTRACT

   **Owns:** a project's stops put in order: neighbours with one cause fold into one, eight
   each way of now are drawn and the rest is counted at an end, and the line has the worst of
   its stops as its sentence. ``more`` gives further stops from the last one drawn. A stop says whether it opens
   its sheet or the task's screen.

   **Never does:** choose a mark or a width.

.. comp:: ``oracle/stopsheet``
   :id: COMP_ORACLE_STOPSHEET
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_STOPKINDS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_CONTRACT, COMP_ORACLE_LINEHALTS, COMP_ORACLE_SLOTS, COMP_ORACLE_READS

   **Owns:** one stop, tapped: how it stands, what may be done, its model, its effort and who signed them,
   and the ids behind it. It words the actions the chain offers and orders them by the
   kind's entry; a feature's own stand where the kind names them, else at the end. ``steps`` is what
   the lines add to a task's own screen, each with what it does (:need:`DEC_ADR_045_I14B`). "Open the conversation", "See what changed" and "Show the conversations" open screens of other
   features; one that nobody has is not drawn (``leads``, which its caller hands it, :need:`DEC_ADR_045_I26B`).

   Of a suggestion it is the whole text, by whom and when it was made, what waits for it and what it waits for, the times it can be put
   off for, and what is asked where other suggestions wait for it (:need:`DEC_ADR_045_B287`).

   **Never does:** offer an action ``chainview`` does not offer.

.. comp:: ``oracle/linecards``
   :id: COMP_ORACLE_LINECARDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_LINES, COMP_ORACLE_LINEHALTS, COMP_ORACLE_STOPKINDS, COMP_ORACLE_STOPSHEET, COMP_ORACLE_BUDGET, COMP_ORACLE_CONTRACT, COMP_CORE_SETTINGS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_READS, COMP_CORE_PLAINWORDS

   **Owns:** what waits for the user on the lines, as cards: a window nothing reopens, a
   budget that cannot be read, a setting of the Mac's own that was loosened (one card for the
   Mac, whether or not a task is under way, in the words the chain holds its starts with,
   leading to Settings at that setting; the same card says it where these settings cannot be checked),
   tasks that did not start (one a project, with "Start the next task", or "Resume" in a batch), circles, tasks that
   are cut off; and the week's figure, which opens the budget's screen, with the count of suggestions put off, which opens their list. Tasks behind one cause are one card.
   A suggestion is no card (:need:`DEC_ADR_045_B287`).

   **Never does:** order or fold cards; show what a session asks.

.. comp:: ``oracle/linescreens``
   :id: COMP_ORACLE_LINESCREENS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_LINES, COMP_ORACLE_LINECARDS, COMP_ORACLE_LINEHALTS, COMP_ORACLE_SLOTS, COMP_ORACLE_STOPKINDS, COMP_ORACLE_STOPSHEET, COMP_ORACLE_BUDGET, COMP_ORACLE_LINEWORDS, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT

   **Owns:** the first screen, one project's screen and the list of its suggestions as values (the row that counts them on the first two, :need:`DEC_ADR_045_B287`), whether anything is asked on
   each, and the cards and counts the feature puts there (``contribution``).

   **Never does:** say that nothing waits further than it is known, or while a line says that
   it is the user's call: a call no card has is said to be on its line.

.. comp:: ``oracle/lineroutes``
   :id: COMP_ORACLE_LINEROUTES
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_LINES, COMP_ORACLE_LINESCREENS, COMP_ORACLE_STOPSHEET, COMP_ORACLE_BUDGET, COMP_ORACLE_ADDING, COMP_ORACLE_SLOTS, COMP_ORACLE_ROUTES, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT

   **Owns:** the six routes ``/lines``, ``/line``, ``/stops``, ``/stop``, ``/suggestions`` and ``/budget`` (:doc:`the-week-s-budget`), those below ``/adding`` (:doc:`adding`), and the sentence
   for what is no longer there. It asks every feature for its cards once for each read of the machine, and makes the first screen as often
   (``once``, :need:`DEC_ADR_050_D1`). It is the
   plug-in's entry in the engine: ``contribution`` is the feature as the host is handed it, its
   routes with it.

   **Never does:** decide what a stop is.

.. comp:: ``oracle/linewords`` and ``oracle/lostwords``
   :id: COMP_ORACLE_LINEWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS

   **Owns:** the few forms the stops, the sheet and the cards share, so a number, a day, a
   title or when something comes reads the same on each, and a text of a document is read without its marks (``readable``); and, in ``lostwords``, one entry for each reason a job has
   no window, what happened and where to act, in the app's words. Today's page keeps a table
   of its own.

   **Never does:** decide which reason holds (``oracle/chain`` does).
