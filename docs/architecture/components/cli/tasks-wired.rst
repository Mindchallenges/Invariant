The tasks, wired
================

What the command line lends the feature of the tasks and their conversations, beside ``cli/main``, which hands it what it needs.

.. comp:: ``cli/task_wiring``
   :id: COMP_CLI_TASK_WIRING
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_ORACLE_TALKREADS, COMP_ORACLE_STEPWORDS, COMP_ORACLE_WAYWORDS, COMP_ORACLE_GATES, COMP_ORACLE_ACTIONROUTES, COMP_ORACLE_DEEDWORDS, COMP_CORE_GIT, COMP_CORE_ERRORS

   **Owns:** what ``oracle-sessions`` is lent of the host: the talker and its seam, the words of a step, what a device ran, what a checkpoint
   declares, the ways, and how much in a folder no task uses never landed, asked of git once for each read or look that needs it (:need:`DEC_ADR_045_I26B`, :need:`DEC_ADR_050_D3`), and what has that screen made ahead while it is open (:need:`DEC_ADR_050_I5`). The feature's entry puts its pages together from that, and from what a new conversation needs (:need:`COMP_CLI_TALK_WIRING`), which passes through here. ``reads_more`` is what the reader of the machine is told beside the scan: a row as
   its conversation shows it now, and the open sign-offs by the task each plan names. Which screens a notice may open: those of the features that have a line here and are in the built app.

   **Never does:** import a module of the feature: ``cli/main``, the composition root, hands the entry over.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _ORACLE_FEATURES"]:::component --> WIRE["cli/task_wiring"]:::component
       WIRE --> LENT["stepwords, waywords, gates, actionroutes, talkreads"]:::component
       WIRE --> GIT["core/git: unlanded"]:::component
       WIRE -. "is handed" .-> DESK["oracle/signing: SigningPage"]:::component
       MAIN -- "hands over" --> T["oracle/tasks"]:::component
       WIRE -- "contribution, with what is lent" --> T
       T --> CONV["oracle/conversations"]:::component
