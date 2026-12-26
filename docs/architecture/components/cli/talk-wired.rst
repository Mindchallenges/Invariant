A new conversation, wired
=========================

.. comp:: ``cli/talk_wiring``
   :id: COMP_CLI_TALK_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I26D
   :uses: COMP_CLI_RUN_WIRING, COMP_CLI_MODEL_CHOICES, COMP_CLI_SETTING_WIRING, COMP_CLI_NOTE_WIRING, COMP_ORACLE_STARTSESSION, COMP_ORACLE_SCAN, COMP_ORACLE_TALK, COMP_CORE_HOME, COMP_CORE_ERRORS

   **Owns:** what opening a conversation asks of a project and of the Mac, the filling of ``oracle/newtalk``'s port ``TalkDesk`` (an Adapter, ``patterns.rst#gof.adapter``), ``MacTalks``: the models it can run on, each with whether it asks for the passkey; whether anything on the line starts by itself, a task of the user's or an item of
   the backlog; the private words in a text; what a program takes for a command of its own, asked of the host's talk seam; what the command would open now, asked of the ``Starter`` the page and the dashboard use; which open conversation has a name, and its row's key, but of none whose task is in another conversation by now, since that key leads to the other; and the private file the command reads the first message from.

   **Never does:** import a module of the feature, which ``cli/main`` hands over by the feature's entry; word a sentence of the sheet; decide what a conversation is called.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _sessions_feature"]:::component --> TW["cli/talk_wiring"]:::component
       MAIN -- "hands in" --> ST["oracle/startsession: Starter"]:::component
       TW -- "find_started, session_name, MAX_PROMPT" --> ST
       TW --> MC["cli/model_choices: the models"]:::component
       TW -- "private, course" --> NW["cli/note_wiring"]:::component
       TW -- "the runs, the private file" --> RW["cli/run_wiring"]:::component
       TW -- "refuses, current_host" --> TK["oracle/talk: SessionTalk"]:::component
       MAIN -- "hands it to" --> N["oracle/tasks, oracle/newtalk"]:::component
