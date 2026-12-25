Asking the user: the plug-in ``ask`` and its desk
=================================================

.. comp:: ``cli/commands/ask``
   :id: COMP_CLI_ASK
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_QUESTIONS

   **Owns:** the verbs of ``invariant ask`` (:need:`DEC_ADR_045_D18`,
   :need:`DEC_ADR_045_I8`): ``file``, ``wait``, ``reply``, ``answered``, ``withdraw``,
   ``list`` and ``show``, each an entry of ``VERBS``; what each tells the agent to run next
   (``words``); and reading what a question attaches from the question file's own folder
   (``sources``). Printing an answer is what makes it read, so it is printed first and marked
   after. Its own tests lie in its folder and import nothing else of invariant;
   ``tests/test_ask_plugin.py`` collects them.

   **Never does:** import host code (it is handed its ``Ports``); answer a question:
   ``answered`` hands in words that count only where the window's own record heard them.

.. comp:: ``cli/question_desk``
   :id: COMP_CLI_QUESTION_DESK
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_QUESTIONS, COMP_CORE_QUESTIONSTORE, COMP_CORE_PRIVACY, COMP_CORE_MANIFEST, COMP_ORACLE_ATTENTION, COMP_ORACLE_APPFILES

   **Owns:** the use case of a question put together once for the three places it is used
   (the command, the web agent, the watcher), so that they cannot disagree on what a secret
   is, which settings a project has or what counts as typed by a person. ``HeardInWindow``
   answers from the prompt hook's record (``patterns.rst#gof.strategy``);
   ``shown_on_the_page`` says whether a paired device can open a question whole: one is
   paired, and the built app has the plug-in. ``filed_questions`` lists what each session
   waits on for today's page, each with its address in the app, or none where the served app
   has no such screen (:need:`DEC_ADR_045_B236`).

   **Never does:** decide what a step may do.
