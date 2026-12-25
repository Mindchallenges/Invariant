The tasks, wired
================

What the command line puts together for a task's screen, beside ``cli/main``, which hands it what it needs.

.. comp:: ``cli/task_wiring``
   :id: COMP_CLI_TASK_WIRING
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_ORACLE_CONVERSATIONS, COMP_ORACLE_TALKREADS, COMP_ORACLE_STEPWORDS, COMP_ORACLE_WAYWORDS, COMP_ORACLE_GATES, COMP_ORACLE_ACTIONROUTES, COMP_ORACLE_APPADDRESS, COMP_ORACLE_SIGNING, COMP_ORACLE_DEEDWORDS

   **Owns:** the feature ``oracle-sessions`` put together: the conversations' page with the sentence of a choice as its
   ``about`` and what waits outside of a conversation as its ``outside``, both the feature's, and what the task's screen is lent of the host. ``reads_more`` is what the reader of the machine is told beside the scan: a row as
   its conversation shows it now, and the open sign-offs by the task each plan names. Which screens a notice may open: those of the features that have a line here and are in the built app.

   **Never does:** import the feature's module: ``cli/main``, the composition root, hands it over.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _ORACLE_FEATURES"]:::component --> WIRE["cli/task_wiring"]:::component
       WIRE --> CONV["oracle/conversations"]:::component
       WIRE --> LENT["stepwords, waywords, gates, actionroutes"]:::component
       WIRE --> DESK["oracle/signing: SigningPage"]:::component
       MAIN -- "hands over" --> T["oracle/tasks"]:::component
       WIRE -. "fills Lent" .-> T
