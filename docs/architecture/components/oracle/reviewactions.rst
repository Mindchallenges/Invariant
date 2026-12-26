``oracle/reviewactions``
========================

.. comp:: ``oracle/reviewactions``
   :id: COMP_ORACLE_REVIEWACTIONS
   :part_of: SUB_ORACLE

   **Owns:** the Recent reviews feed's one action, Overturn… (ADR-040 D9,
   :need:`DEC_ADR_040_I4`): its key, ``<project>|review:overturn:<session>:<rule>``
   (``action_key``, ``parse_key``, ``job_row``: one overturn per landing at
   a time); which verdicts of a landing offer it (``offers``: the latest of
   each rule whose status is ``pass`` or ``na``); and the step
   (``derive``): from a fresh read of the landing through the ``Reviews``
   port, ``invariant guidelines verdicts overturn <session> <rule> --note
   <text>`` in the project's root, as a ``chainview.Derived``, or why not.
   Pure but for the port's read. Since ADR-043 increment 3, the step's
   facts carry the verdict's rule ``title`` from that read, for the
   confirm's words (:need:`DEC_ADR_043_I3`). Since :need:`DEC_ADR_045_I26B` one whose
   follow-up has not landed is offered no more, since the command refuses it, and ``derive`` is
   handed the scan for private text, so that a note with some is refused before it is confirmed

   **Never does:** Run or write anything; import ``hosts/``; word what the
   panel says; find private text itself, or name what was found
