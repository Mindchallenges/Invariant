``core/recordcut``
==================

.. comp:: ``core/recordcut``
   :id: COMP_CORE_RECORDCUT
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_047_D7, DEC_ADR_047_D11
   :uses: COMP_CORE_PAGEMOVES, COMP_CORE_PAGES, COMP_CORE_DOCFORMAT

   **Owns:** the plan that cuts a long decision record. It knows a record's shape: the need
   and the table of increments that stay on the record's page, the list of decisions it
   keeps there, and what leaves, in which order: the decisions, then the notes, then the
   context and the rest, the rulings last. It packs what leaves into pages of the folder
   beside the record, as many decisions on each as fit and one that is too long alone, and
   says what each page is called.

   **Never does:** move the text or prove the result, which ``core/pagemoves`` and
   ``core/moveproof`` do as for any other plan; read or write a file; change a word of a
   decision.

   **Uses:** ``core/pagemoves`` for the old page it reads and the plan it makes, ``core/pages``
   for the packing and the length, and ``core/docformat`` for the heading the increments
   stand under.
