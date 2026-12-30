Leftovers, for the app
======================

Part of the engine's half of the plug-in ``oracle-sessions`` (:doc:`a-tasks-screen`), added by :need:`DEC_ADR_045_I26B`: the tasks nothing else on the first screen leads to (:need:`DEC_ADR_045_I27B`), and the conversations and folders that outlived their task. What the
screen says is :doc:`/architecture/interfaces/oracle-app/leftovers`; how a conversation is closed, :doc:`/architecture/functions/windows/close`.

.. comp:: ``oracle/leftovers``
   :id: COMP_ORACLE_LEFTOVERS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT, COMP_CORE_PLAINWORDS, COMP_ORACLE_TASKSCREEN, COMP_ORACLE_TASKWORDS

   **Owns:** ``Project.stayed`` and ``Reads.left`` as the contract's ``Leftovers``: the first line, which says what happens if nothing is done, apart for a conversation Oracle reopens by itself and for one that waits for a paused project; a task's row, by how its conversation or its landing stands, with the step its own screen has, a conversation's row by one table of how it stands, with the step the engine recommends for it as its button or the reason why there is none, a folder's row, and their count. What it needs of others is lent
   (``Lent``): the words of a step, what an agent said last, and how much in a folder never landed, with ``expects``, which is told beforehand of which folders that is asked. The feature's entry (:need:`COMP_ORACLE_TASKS`) serves its route and names its screen, and has it made ahead while it is open (:need:`DEC_ADR_050_I5`).

   **Never does:** decide what may be closed, or close it; read a conversation or git itself; show what calls for the user: that has a card.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/sessions"]:::component -- "/api/v1/leftovers" --> T["oracle/tasks"]:::component
       T -- "made of each new read while it is open" --> AH["oracle/ahead: screen, lent by the host"]:::component
       AH --> L["oracle/leftovers"]:::component
       L -- "Reads.left, Project.stayed" --> R["oracle/reads"]:::component
       L -- "a step's words, a task's step" --> TS["oracle/taskscreen: StepWords, due_step"]:::component
       R -- "left_of" --> SR["oracle/sessionreads"]:::component
       T -- "what was said last" --> CONV["oracle/conversations"]:::component
       W["cli/task_wiring"]:::component -. "a step's words, what a folder holds" .-> T
       W --> GIT["core/git: unlanded"]:::component
