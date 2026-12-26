A task's model and effort, wired
================================

.. comp:: ``cli/model_choices``
   :id: COMP_CLI_MODEL_CHOICES
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I18B, DEC_ADR_045_I26C
   :uses: COMP_CLI_SETTING_WIRING, COMP_CLI_SETTING_FACTS, COMP_CLI_SIGNED_ENTRIES, COMP_CORE_SETTINGS, COMP_CORE_SETTINGS_ORDERS, COMP_CORE_MODELLINE, COMP_CORE_QUEUE, COMP_CORE_MANIFEST

   **Owns:** what the screen "A task's model and effort" asks of the project and the host, the filling of ``oracle/taskmodel``'s port
   ``EntryDesk`` (an Adapter, ``patterns.rst#gof.adapter``): a queued entry as it is now, with those joined into it and the queue's digest; the models and the efforts it may
   have, from the smallest, each with how it compares with the project's own and whether it asks for the passkey (what the task has
   now is there too: by its size where no list of the project names it, last where it has none); and what one
   model and one effort together would need; and for a new task the routes too, and what route, model and effort would need all at once; and whether a waiting task's signature is for its route too, as the queue's use case says it, which ``cli/main`` hands in. Bigger is what ``core/settings`` calls looser of "Main conversation" and "Effort", so the
   settings and a task cannot disagree; the line where the user's signature starts, and the levels there are, are :need:`COMP_CLI_SIGNED_ENTRIES`'s, which the queue asks too.

   And what a level is called in words, for the reads (``Task.effort``) and for what is signed (:need:`COMP_CLI_SIGNOFF_WIRING`).

   **Never does:** write the queue; word a sentence of the screen; import a module of the feature, which ``cli/main`` hands over.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _settings_feature"]:::component --> MC["cli/model_choices"]:::component
       MC -- "the models, what is never used" --> SW["cli/setting_wiring"]:::component
       MC -- "what a level is called" --> FACTS["cli/setting_facts"]:::component
       MC -- "compare, in_words" --> CSET["core/settings"]:::component
       MC -- "the model line, the levels the queue takes" --> SE["cli/signed_entries"]:::component
       MC -- "queue_digest" --> CQ["core/queue"]:::component
       MAIN -- "hands in: the line, and whether its signature is for the route" --> DQ["domains/queue"]:::component
       MAIN -- "hands it to" --> TM["oracle/taskmodel"]:::component
