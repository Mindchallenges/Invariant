``cli/commands/queue/join``
===========================

.. comp:: ``cli/commands/queue/join``
   :id: COMP_CLI_QUEUE_JOIN
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_D23, DEC_ADR_046_I8
   :uses: COMP_DOMAINS_QUEUE

   **Owns:** in the plug-in ``queue``: the handler of ``invariant queue join``: the offers in words, and the question before
   entries are joined.

   **Never does:** import host code; join anything without the yes that the confirmation it is handed answers.
