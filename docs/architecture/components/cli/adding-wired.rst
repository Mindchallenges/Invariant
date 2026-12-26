A new task, wired
=================

.. comp:: ``cli/adding_wiring``
   :id: COMP_CLI_ADDING_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I26C
   :uses: COMP_CLI_RUN_WIRING, COMP_CLI_MODEL_CHOICES, COMP_CLI_SETTING_WIRING, COMP_CLI_NOTE_WIRING, COMP_CORE_QUEUE, COMP_CORE_HOME, COMP_CORE_ERRORS

   **Owns:** what adding a task asks of a project, the filling of ``oracle/adding``'s port ``TaskDesk`` (an Adapter, ``patterns.rst#gof.adapter``), ``ProjectTasks``: the routes, models and efforts it can have, each with whether it asks for the passkey and what can go wrong; what all three
   together would need; whether its line starts anything by itself; the private words in a text; whether an open entry has the very same words; what it would be called on the line, asked of the queue's use case that ``cli/main`` hands in; and the private file the command reads the words from. Which model is bigger is
   :need:`COMP_CLI_MODEL_CHOICES`'s, which route has fewer checkpoints ``core/settings``', so a task and the settings cannot disagree.

   **Never does:** import a module of the feature, which ``cli/main`` hands over; word a sentence of the sheet.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _lines_feature"]:::component --> AW["cli/adding_wiring"]:::component
       AW --> MC["cli/model_choices: the models, the efforts"]:::component
       MC --> CS["core/settings: compare, warning"]:::component
       MAIN -- "hands in, for what a task will be called" --> DQ["domains/queue"]:::component
       AW -- "private, course" --> NW["cli/note_wiring"]:::component
       AW -- "the runs, the private file" --> RW["cli/run_wiring"]:::component
       MAIN -- "hands it to" --> A["oracle/lineroutes, oracle/adding"]:::component
