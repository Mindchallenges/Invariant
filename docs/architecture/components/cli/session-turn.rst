``cli/commands/session/turn``
=============================

.. comp:: ``cli/commands/session/turn``
   :id: COMP_CLI_SESSION_TURN
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_D16, DEC_ADR_046_I6
   :uses: COMP_DOMAINS_LANDING

   **Owns:** in the plug-in ``session``: the handler of ``invariant session turn``, how ``--wait``,
   ``--give-back`` and ``--show`` are read together, and its exit code.

   **Never does:** import host code: ``cli/main`` hands it the use case and the function that prints
   (``patterns.rst#enterprise.dependency-injection``); decide whose turn it is.

The rest of the ``session`` group is still in ``cli/main`` until it moves here (:need:`IDEA_072`).
