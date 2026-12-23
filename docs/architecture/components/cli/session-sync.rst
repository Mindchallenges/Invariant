``cli/commands/session/sync``
=============================

.. comp:: ``cli/commands/session/sync``
   :id: COMP_CLI_SESSION_SYNC
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_D17, DEC_ADR_046_I6
   :uses: COMP_DOMAINS_LANDING

   **Owns:** in the plug-in ``session``: the handler of ``invariant session sync`` and its words: how many
   files came in, which verdicts were carried over, which rules are to be judged again, and what else is
   owed before the landing, with the lines to run.

   **Never does:** import host code: ``cli/main`` hands it the use case, the folder it was called in and
   the function that prints (``patterns.rst#enterprise.dependency-injection``); run git; decide what is
   owed.
