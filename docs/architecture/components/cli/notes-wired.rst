Notes, wired
============

.. comp:: ``cli/note_wiring``
   :id: COMP_CLI_NOTE_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I24B
   :uses: COMP_DOMAINS_QUEUE, COMP_DOMAINS_WORKITEM, COMP_DOMAINS_SESSION, COMP_CORE_MANIFEST, COMP_CORE_PRIVACY, COMP_CORE_QUEUE

   **Owns:** what the notes ask of a project. ``LineSorter`` fills the notebook's port ``Sorter`` (an Adapter, ``patterns.rst#gof.adapter``) over the
   queue's use case: the open entry "Sort your notes" of a project or a new one, with its first prompt from ``core/manifest``, and how an entry stands.
   ``private`` finds the words of a text that must not be kept, ``course`` reads from a project's settings what becomes of a note there, and ``marked``
   which item has a note's mark. ``command_ports`` puts together what ``invariant oracle notes`` is handed.

   **Never does:** import a module of the Library, whose entry ``cli/main`` hands over; word anything the app shows; place an item.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _ORACLE_FEATURES"]:::component --> WIRE["cli/note_wiring"]:::component
       MAIN -- "hands over" --> LIB["documents/feature: Library, Notebook"]:::component
       WIRE -- "Sorter, private, course" --> LIB
       WIRE --> Q["domains/queue: sort_notes, mirror"]:::component
       WIRE -- "Ports" --> CMD["cli/commands/oracle/notes"]:::component
