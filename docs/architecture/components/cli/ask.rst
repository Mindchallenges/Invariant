Asking the user: the plug-in ``ask`` and its desk
=================================================

.. comp:: ``cli/commands/ask``
   :id: COMP_CLI_ASK
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_QUESTIONS

   **Owns:** the verbs of ``invariant ask`` (:need:`DEC_ADR_045_D18`,
   :need:`DEC_ADR_045_I8`): ``file``, ``wait``, ``reply``, ``answered``, ``withdraw``,
   ``list`` and ``show``, each an entry of ``VERBS``; what each tells the agent to run next
   (``words``), first of all the dialog to open with it, word for word, as its host spells it
   (:need:`DEC_ADR_045_B236B`); and reading what a question attaches from the question file's own folder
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
   ``ProjectSettings`` reads what a project says of its questions each time it is asked and keeps nothing (:need:`DEC_ADR_050_D7`), and a step of the watcher asks it once for each project; where
   that cannot be read, none is offered aloud or deleted;
   ``shown_on_the_page`` says whether a paired device can open a question whole: one is
   paired, and the built app has the plug-in. ``filed_questions`` lists what each session
   waits on for today's page, each with its address in the app, or none where the served app
   has no such screen (:need:`DEC_ADR_045_B236`). ``dialogs_shown`` tells the scan how what each
   window's dialog asks stands (:need:`DEC_ADR_045_B236B`). ``TappedInDialog`` is the dialog's
   witness: it takes only the call that was let through for the question.

   **Never does:** decide what a step may do.

.. comp:: ``cli/dialog_desk``
   :id: COMP_CLI_DIALOG_DESK
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_QUESTIONS, COMP_CORE_DIALOGS, COMP_HOSTS_CLAUDE_CODE_DIALOG, COMP_ORACLE_ATTENTION
   :decided_by: DEC_ADR_045_B236B, DEC_ADR_045_B236C

   **Owns:** a filed question's open dialog, from hook to hook, a Mediator
   (``patterns.rst#gof.mediator``) between the host's dialog and the question's steps.
   ``DialogDesk.heard`` takes each hook event: ``pre-tool-use`` notes on the question which
   call shows it, ``permission-request`` waits beside the dialog and closes it when Oracle has
   the answer, the user asks back or puts it off, ``post-tool-use`` keeps what was tapped and
   tells the agent which answer counts, and a new prompt, a turn's or a conversation's end
   says that no dialog is open any more. A dialog that is closed for one of its questions hands
   the agent the call that asks the others. What fails is handed on to be recorded.
   ``dialogs_for`` says which calls ``ask file`` prints, by the same reasons
   ``questions.filed`` refuses one for (``core/dialogs.barred``). ``window_closes`` reads
   whether Oracle can close a dialog of a window. The facts of ``QuestionTool`` itself are put
   together by the composition root (``host_question_tool``).
   The host's dialog, the steps and the attention record are handed in.

   **Never does:** answer for the user: what was tapped is read from the host's result; type
   into a window; cost a tool call its answer, since what fails here leaves the dialog alone;
   keep a failure to itself.
