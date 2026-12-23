``core/pagemoves``
==================

.. comp:: ``core/pagemoves``
   :id: COMP_CORE_PAGEMOVES
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_047_D6, DEC_ADR_047_D11
   :uses: COMP_CORE_PAGES, COMP_CORE_DOCFORMAT

   **Owns:** a move of text from old pages to new ones, worked out in memory. It reads a
   plan and names what is wrong with it, cuts the old pages into the pieces the plan names
   (a section, a need, a run of paragraphs) and names each line that is in none of them or
   in two, puts the new pages together, and says where the text of each old heading went.
   A link written relative to the old folder is written for the new one.

   **Never does:** read or write a file; decide where a piece belongs, which the plan says;
   reword text; vouch for its own work (``core/moveproof`` reads the result back); make the
   plan of a decision record (``core/recordcut`` does).

   **Uses:** ``core/pages`` for sections, needs, labels, packing and length, and
   ``core/docformat`` for the links in a text. ``core/pages`` never asks it anything.

   A plan and a piece are value objects (``domain.value-object``).
