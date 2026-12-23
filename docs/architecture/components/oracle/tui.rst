``oracle/tui``
==============

.. comp:: ``oracle/tui``
   :id: COMP_ORACLE_TUI
   :part_of: SUB_ORACLE

   **Owns:** The Textual app: the table, its refresh, and the confirm, info and output
   modals. Imported only by ``oracle tui``. Its "New session" Start binds the
   model and the effort level the confirm showed (:need:`DEC_ADR_030_D6`,
   :need:`DEC_ADR_039_I1`)

   **Never does:** Decide what ``dashboard`` and ``actions`` decide

``OTUI`` is the dashboard (increment 7), and the only module in the library
that needs a dependency beyond PyYAML: Textual, the ``invariant[oracle]``
extra (ADR-007 D19). The arrow into it is dotted because the CLI imports it
only inside ``oracle tui``, so nothing else ever loads it, and a missing extra
is a usage error. What the dashboard decides lives beside it in two modules
that import no toolkit: ``ODASH`` (``OTUI --> ODASH``) chooses the document,
the watcher's snapshot while ``ODASH --> OWATCH``'s ``snapshot_status`` calls it
fresh, else an in-process scan, and turns rows into lines, naming them by
``recommend.row_label`` (``ODASH --> OSIG``). ``OACT`` turns a recommendation into
the step a confirm modal shows and dispatches it once confirmed. ``CLI --> ODASH`` is also ``oracle list``'s status flag, so the two surfaces spell it
once. The host facts an action needs, which variables are host markers and
how a terminal is opened, are ``claude_code_launch``'s, so the CLI hands them
to ``OACT`` (``CLI -. injects without_host_markers and the handoff launcher .-> CCLAUNCH``), the probe's shape a third time. A terminal step reuses the
``session handoff`` launch, its launcher seam and its successor watch, and no
``oracle → hosts`` arrow appears (ADR-007 D18).
