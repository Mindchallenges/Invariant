The week's budget, for the app
==============================

Part of the engine's half of the plug-in ``oracle-queues`` (:doc:`lines`), added by :need:`DEC_ADR_045_I26B`. What the screen says is :doc:`/architecture/interfaces/oracle-app/budget`; what holds the
lines, :doc:`/architecture/functions/queue/usage-hold`.

.. comp:: ``oracle/budget``
   :id: COMP_ORACLE_BUDGET
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_CONTRACT

   **Owns:** ``reads.Usage`` as the contract's ``Budget``: which of its five cases holds, by one table, and what each says; the two limits of the plan and when each starts anew, in the Mac's own days; how a share is said (``share``); the first screen's figure, with how old
   it is once the reading counts no more (``counted``); and what follows if nobody does anything. :need:`COMP_ORACLE_LINEROUTES` serves its route and :need:`COMP_ORACLE_LINESCREENS` names its screen.

   **Never does:** word when something comes (``coming`` of :need:`COMP_ORACLE_LINEWORDS`); decide whether the lines are held (``oracle/usage`` does); lift the hold: "Go ahead" is the chain's own action, by its key; round a share up.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/queues"]:::component -- "/api/v1/budget" --> LR["oracle/lineroutes"]:::component
       LR --> B["oracle/budget"]:::component
       C["oracle/linecards: the figure"]:::component --> B
       B -- "Usage, Go ahead's key" --> R["oracle/reads"]:::component
       R -- "made from" --> CV["oracle/chainview"]:::component
       CV --> U["oracle/usage: the reading, the hold"]:::component
