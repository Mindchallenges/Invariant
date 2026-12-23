``cli/commands/queue/parts``
============================

.. comp:: ``cli/commands/queue/parts``
   :id: COMP_CLI_QUEUE_PARTS
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_I3
   :uses: COMP_DOMAINS_QUEUE

   **Owns:** in the plug-in ``queue``: the handler of ``invariant queue parts``, how ``--parts``,
   ``--unknown`` and ``--why`` are read together (``queue add`` asks it too), and the words
   ``queue list`` shows for them.

   **Never does:** import host code: ``cli/main`` hands it the queue's use case, the function
   that prints and the error it refuses with (``enterprise.dependency-injection``); judge a
   part.
