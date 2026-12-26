Leftovers, for the app
======================

Part of the engine's half of the plug-in ``oracle-sessions`` (:doc:`a-tasks-screen`), added by :need:`DEC_ADR_045_I26B`: the conversations and folders that outlived their task. What the
screen says is :doc:`/architecture/interfaces/oracle-app/leftovers`; how a conversation is closed, :doc:`/architecture/functions/windows/close`.

.. comp:: ``oracle/leftovers``
   :id: COMP_ORACLE_LEFTOVERS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT, COMP_CORE_PLAINWORDS, COMP_ORACLE_TASKSCREEN

   **Owns:** ``Reads.left`` as the contract's ``Leftovers``: the first line, a conversation's row by one table of how it stands, with the step the engine recommends for it as its button or the reason why there is none, a folder's row, and their count. What it needs of others is lent
   (``Lent``): the words of a step, what an agent said last, and how much in a folder never landed. The feature's entry (:need:`COMP_ORACLE_TASKS`) serves its route and names its screen.

   **Never does:** decide what may be closed, or close it; read a conversation or git itself; show what calls for the user: that has a card.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/sessions"]:::component -- "/api/v1/leftovers" --> T["oracle/tasks"]:::component
       T --> L["oracle/leftovers"]:::component
       L -- "Reads.left" --> R["oracle/reads"]:::component
       L -- "a step's words" --> TS["oracle/taskscreen: StepWords"]:::component
       R -- "left_of" --> SR["oracle/sessionreads"]:::component
       T -- "what was said last" --> CONV["oracle/conversations"]:::component
       W["cli/task_wiring"]:::component -. "a step's words, what a folder holds" .-> T
       W --> GIT["core/git: unlanded"]:::component
