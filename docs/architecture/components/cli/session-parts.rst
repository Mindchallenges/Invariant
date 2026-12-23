``cli/commands/session/parts``
==============================

.. comp:: ``cli/commands/session/parts``
   :id: COMP_CLI_SESSION_PARTS
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_D22, DEC_ADR_046_I7
   :uses: COMP_DOMAINS_LOOKS

   **Owns:** in the plug-in ``session``: the handler of ``invariant session parts``, how the parts,
   ``--unknown`` and ``--why`` are read together, what the agent is told to do next, and the exit code:
   0 to go on, 1 when it was put back or has to be run again.

   **Never does:** import host code or judge a part.
