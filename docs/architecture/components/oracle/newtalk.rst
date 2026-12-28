A new conversation, for the app
===============================

Part of the engine's half of the plug-in ``oracle-sessions`` (:doc:`a-tasks-screen`), added by :need:`DEC_ADR_045_I26D`. What the sheet says is
:doc:`/architecture/interfaces/oracle-app/new-task`, its second half; the way from a tap to an open conversation, :ref:`start-from-the-app`.

.. comp:: ``oracle/newtalk``
   :id: COMP_ORACLE_NEWTALK
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_CORE_ERRORS, COMP_CORE_SIGNING

   **Owns:** the routes below ``/conversation/new`` and every sentence of the sheet that is not a button's: what a new conversation can be in a project, the plan of one with what was looked at, and how it ended, up to the key of the conversation it became. A plan is checked for what a
   person can put right on the phone, then it is an ``Offered`` over this feature's own four routes (``signedruns.Followed``), whose command is ``oracle start-session``. Three tables say it: ``REASONS``, why a passkey is asked; ``BESIDE``, what an open conversation does to the project's line, by how that stands; and
   ``STANDS``, what became of one that was opened. The first message is in no argument of a command, and in no line of the audit, which has the project.
   What it asks of a project and of the Mac is its port ``TalkDesk``, an Adapter's (``patterns.rst#gof.adapter``), which :need:`COMP_CLI_TALK_WIRING` fills. :need:`COMP_ORACLE_TASKS` serves its routes.

   **Never does:** make a name, or say one otherwise than every list does (``sessionreads.spelled``); know which model is bigger or what a program takes for a command; scan a text; open anything; promise that a task starts.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/sessions"]:::component -- "/api/v1/conversation/new" --> TA["oracle/tasks"]:::component
       TA --> N["oracle/newtalk"]:::component
       N -- "Offered, Followed" --> T["oracle/signedruns: Turns"]:::component
       N -- "the line as it is, a name in words" --> R["oracle/reads"]:::component
       TW["cli/talk_wiring"]:::component -. "fills TalkDesk" .-> N
       T -. "oracle start-session" .-> E["invariant"]:::component
