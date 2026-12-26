A new task, for the app
=======================

Part of the engine's half of the plug-in ``oracle-queues`` (:doc:`lines`), added by :need:`DEC_ADR_045_I26C`. What the sheet says is
:doc:`/architecture/interfaces/oracle-app/new-task`; what comes of the words, :doc:`/architecture/functions/oracle-app/a-task-is-added`.

.. comp:: ``oracle/adding``
   :id: COMP_ORACLE_ADDING
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_READS, COMP_ORACLE_LINEHALTS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_CORE_ERRORS, COMP_CORE_SIGNING

   **Owns:** the routes below ``/adding`` and every sentence of the sheet that is not a button's: what a new task can be in a project, the plan of one, and how it ended. A plan is checked for what a
   person can put right on the phone (private words, too many, the same words there already, a task to stand behind that is over, a choice that is gone), then it is an ``Offered`` over
   this feature's own four routes (``signedruns.Followed``), whose command is ``queue add``. Why a passkey is asked is one entry each of ``REASONS``; how a place is told to the command and what is said of it at the end, one each of ``PLACES``. What comes of
   the task once it is on the line it asks ``linehalts.comes``, as every place that promises a start.
   What it asks of a project is its port ``TaskDesk``, an Adapter's (``patterns.rst#gof.adapter``), which :need:`COMP_CLI_ADDING_WIRING` fills. :need:`COMP_ORACLE_LINEROUTES` serves its routes.

   **Never does:** make a task's name, which the queue does and the plan asks for; know which route has fewer checkpoints or which model is bigger; scan a text; read or write the queue; put a word of the user's into an argument of a command.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/queues"]:::component -- "/api/v1/adding" --> LR["oracle/lineroutes"]:::component
       LR --> A["oracle/adding"]:::component
       A -- "Offered, Followed" --> T["oracle/signedruns: Turns"]:::component
       A -- "the line as it is" --> R["oracle/reads"]:::component
       A --> H["oracle/linehalts: comes"]:::component
       AW["cli/adding_wiring"]:::component -. "fills TaskDesk" .-> A
       T -. "queue add" .-> E["invariant"]:::component
