A conversation opened by signature
==================================

.. comp:: ``cli/signed_start``
   :id: COMP_CLI_SIGNED_START
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I26D
   :uses: COMP_CLI_SIGNED_ENTRIES, COMP_CLI_SETTING_WIRING, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_HOME

   **Owns:** ``--sign`` of ``oracle start-session``: the plan the user signs, which names the conversation, its project, its model and effort and its first message, all of it shown, and besides that the number of the app's run, so that a request once declined is never found again for the next try; the signature, over the route a queue entry's model takes (``CliEntryModels.sign``), which looks once more whether the
   name is still free before it is spent; and the record in this Mac's log of what was signed, since no line and no file of the project keeps one of a conversation.

   **Never does:** say that a conversation needs a signature, which the app does and nobody at the Mac; open it.
