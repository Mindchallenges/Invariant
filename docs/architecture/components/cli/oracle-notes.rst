``cli/commands/oracle/notes``
=============================

.. comp:: ``cli/commands/oracle/notes``
   :id: COMP_CLI_ORACLE_NOTES
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I24B

   **Owns:** in the plug-in ``oracle``: the handlers of ``invariant oracle notes list`` and ``sorted``, how their options are read together, what each prints,
   and what is refused before anything is written.

   **Never does:** import host code or the Library: ``cli/main`` hands it its ``Ports``, the notes, the items, the scan, the mirror and the function that prints
   (``patterns.rst#enterprise.dependency-injection``); decide where an item goes; file one.

What the two commands do is :doc:`/architecture/interfaces/commands/oracle-notes`.

.. mermaid::

   flowchart LR
       MAIN["cli/main"]:::component -- "Ports" --> THIS["commands/oracle/notes"]:::component
       THIS -- "what is not sorted, what came of one" --> BOOK["documents/notebook"]:::component
       THIS -- "after an item" --> MIRROR["domains/queue.mirror"]:::component
