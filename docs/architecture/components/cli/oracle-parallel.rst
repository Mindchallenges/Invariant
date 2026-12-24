``cli/commands/oracle/parallel``
================================

.. comp:: ``cli/commands/oracle/parallel``
   :id: COMP_CLI_ORACLE_PARALLEL
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_D10, DEC_ADR_046_D21, DEC_ADR_046_I8
   :uses: COMP_ORACLE_BATCHSWITCH, COMP_ORACLE_BATCHVIEW

   **Owns:** in the plug-in ``oracle``: the handler of ``invariant oracle chain parallel``, how its options are read
   together, which of them need the user's yes, the plan in words, and what is signed of it; and, in ``status`` beside
   it, the lines ``oracle chain status`` prints for a project whose tasks run side by side.

   **Never does:** import host code: ``cli/main`` hands it the switches, the confirmation, the reading of the machine and
   the function that prints (``patterns.rst#enterprise.dependency-injection``); decide what starts.
