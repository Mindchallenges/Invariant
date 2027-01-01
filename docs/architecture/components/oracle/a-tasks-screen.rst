A task's screen, its cards and its notices
==========================================

The engine's half of the plug-in ``oracle-sessions``, but for the conversation, which has a page of its own
(:doc:`conversations`): one task whole, what waits on it, and the choice of a way
past what stops it (:need:`DEC_ADR_045_I14`, :need:`DEC_ADR_045_I14B`, :need:`DEC_ADR_044_I5`). What the screen
shows is :doc:`/architecture/interfaces/oracle-app/task`; how a choice reaches the agent,
:doc:`/architecture/functions/oracle-app/the-agent-is-told-which-way-to-take`.

.. comp:: ``oracle/tasks``
   :id: COMP_ORACLE_TASKS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TASKSCREEN, COMP_ORACLE_TASKCARDS, COMP_ORACLE_LEFTOVERS, COMP_ORACLE_NEWTALK, COMP_ORACLE_CONVERSATIONS, COMP_ORACLE_TALK, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS, COMP_ORACLE_READS, COMP_ORACLE_TASKWORDS

   **Owns:** the feature's entry, ``contribution``: from what the host lends it makes the task's page and the conversation's, each with
   what it needs of the other, and hands in the routes ``/task`` and ``/leftovers``, the conversation's and those of a new one (:doc:`newtalk`) in one group, the names of the three screens (``task``,
   ``conversation``, ``leftovers``), the cards and the count of what stayed behind (:doc:`leftovers`). ``sentence`` words a choice the app names by a
   rule and a way, and answers ``None`` where the rule does not stop the task any more, has no such way, or has it at
   the Mac only. ``outside`` names what waits for the user outside of a conversation, a sign-off first, then a question it filed, then what
   the task itself calls with, each with the way there (:need:`DEC_ADR_045_I15B`).

   **Never does:** type into a conversation, run a step, or evaluate a checkpoint.

.. comp:: ``oracle/taskscreen``
   :id: COMP_ORACLE_TASKSCREEN
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TASKWORDS, COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT

   **Owns:** one task as the contract's ``Task``: what is asked with the way to answer it (``answer``), what goes on, what stops it with every way past it,
   the step that is due, the last words, how far it is, what more can be done, what happened, and its facts. How it stands is worked out
   once (``Now``) for the screen, the card and what the conversation says of it. Of what
   stops it: a refusal it met is held against what the checkpoints answer now (``stopping``). ``due_step`` alone decides which step the engine recommends can be offered, for the row a task has among the leftovers too, so both offer the same: none where a conversation comes back by itself, and none to remove a folder that never was. ``Lent`` is what the
   screen needs of others, an Adapters' port (``patterns.rst#gof.adapter``): ``cli/task_wiring`` fills what is the host's, the
   feature's entry what was said last (``heard``).

   **Never does:** ask for something without the way to it, or say that an agent waits whose conversation is not open.

.. comp:: ``oracle/taskwords``
   :id: COMP_ORACLE_TASKWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_CORE_PLAINWORDS

   **Owns:** what the screen and the cards say, in tables: the first line by what is asked and which way there is to do it, the parts of each shipped
   route, an event of the record, a cause of a card, and the message that tells an agent a way.

   **Never does:** put an id or a command into a sentence.

.. comp:: ``oracle/taskcards``
   :id: COMP_ORACLE_TASKCARDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TASKWORDS, COMP_ORACLE_TASKSCREEN, COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT

   **Owns:** the cards ``permission``, ``input``, ``stuck``, ``finished``, ``docs`` and ``problem`` of a task, or of a
   conversation that belongs to none, each with "Stopped by “…”." where something stops it. What is answered in the
   conversation opens it (``slots.conversation``). One no task belongs to that cannot be read says where to look: it has no other screen.

   **Never does:** draw what another feature draws: a filed question, a conversation that closed, a sign-off.

What the host keeps beside it
-----------------------------

.. comp:: ``oracle/callreads``
   :id: COMP_ORACLE_CALLREADS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS, COMP_ORACLE_SESSIONREADS

   **Owns:** what calls for the user. ``calling`` says it of one row, from the scan's signals, how its conversation is and
   whether its agent is at work, with what is said first at the beginning (:need:`DEC_ADR_045_I15B`); ``asked``, ``silent`` and ``untold`` say of one sign what it speaks of. A stop, a card, a task's screen
   and a conversation all take it from there, through ``reads``. ``Call`` is a row that calls, with its causes and whether its
   conversation can be opened; ``reads`` hands them out as ``Reads.calls``.

   **Never does:** word a cause.

.. comp:: ``oracle/hostcards``
   :id: COMP_ORACLE_HOSTCARDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_CALLREADS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT, COMP_ORACLE_BUILD, COMP_ORACLE_MOMENTS, COMP_CORE_ERRORS

   **Owns:** the cards of what is the Mac's or a project's and no task's: Oracle is older than what is installed, nothing keeps watch, alerts were lost and reach no device, a
   project or a task's record cannot be read. Only the alerts have a button, and only where Settings can put them right: every other card says what happens by itself, or what is to be done at the Mac. A card is the same on every device, so that of the alerts names the device that lost them, since when, and what its button opens.
   Too little free space is one card of the Mac's too (``space``, :need:`DEC_ADR_051_D9`), with other words under each limit, and how much is free is
   the first count, with a line under it.
   Where alerts reach no device and none was lost, that is a count (:need:`DEC_ADR_045_I27B`). How they stand is lent as an ``Unheard``, which ``cli/alerts_wiring`` fills.

   **Never does:** speak of a task that can be read.

.. comp:: ``oracle/waywords``
   :id: COMP_ORACLE_WAYWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CONTRACT, COMP_CORE_ROUTES

   **Owns:** ``WayWords``, the engine's ways (``core/routes``' data) as the contract's ``Ways`` and ``Follows``, its
   sentences in the app's marks. The sign-offs and the task's screen are both lent it. What comes after the button and
   where a line is typed is each caller's. Where a way's lines are one or the other, only the first stands to
   be copied: it does what the title says.

   **Never does:** decide which way is open.

.. comp:: ``oracle/stepwords``
   :id: COMP_ORACLE_STEPWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SHEETS, COMP_ORACLE_DEEDWORDS, COMP_ORACLE_READS, COMP_ORACLE_MOMENTS, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_ATTACH, COMP_ORACLE_RECOMMEND, COMP_ORACLE_SCAN, COMP_ORACLE_WEBACTIONS

   **Owns:** the app's words for each step the engine recommends, and for sending a finding back, by the command it runs: its title, what it does, its
   sheet, what is said once it is done and where it failed. ``WORDING`` is the app's entry of ``webactions.Wording``.

   **Never does:** offer a step.

.. comp:: ``oracle/appaddress``
   :id: COMP_ORACLE_APPADDRESS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TITLES

   **Owns:** how the address of a screen of the app is written, and ``Addresses``, which answers the front where that
   screen is not there.

   **Never does:** know which feature a screen is of: it is told which screens there are.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/sessions"]:::component -- "/api/v1/task" --> T["oracle/tasks"]:::component
       T --> S["oracle/taskscreen"]:::component
       T --> C["oracle/taskcards"]:::component
       T --> LO["oracle/leftovers"]:::component
       LO --> R
       APP -- "/api/v1/conversation" --> T
       T -- "makes, and serves its routes" --> CONV["oracle/conversations"]:::component
       C --> S
       S --> W["oracle/taskwords"]:::component
       C --> W
       S --> R["oracle/reads"]:::component
       R --> CR["oracle/callreads"]:::component
       CLI["cli/main, cli/task_wiring"]:::component -. "fills Lent" .-> T
       CLI -. "from" .-> LENT["talk, stepwords, waywords, gates, actionroutes"]:::component
