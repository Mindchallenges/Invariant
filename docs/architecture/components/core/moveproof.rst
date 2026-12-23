``core/moveproof``
==================

.. comp:: ``core/moveproof``
   :id: COMP_CORE_MOVEPROOF
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_047_D6, DEC_ADR_047_D7, DEC_ADR_047_D11
   :uses: COMP_CORE_PAGEMOVES, COMP_CORE_PAGES, COMP_CORE_DOCFORMAT

   **Owns:** the proof that a move of text lost nothing. It is handed the old pages, the
   plan and the new pages as they would be written, and nothing the composer worked out. It
   asks each old line which piece it stands in, builds the page it expects from that and
   compares it with the one it reads back: the same lines in each piece, the same needs
   with the same options, the same labels over the same things, every link leading where it
   led. A heading's underline, a link written relative to the old folder and the words the
   command adds are the only differences it lets pass, each checked. It also names a page
   that would be over the limit.

   **Never does:** cut or compose, or trust what did; read or write a file; judge whether a
   piece is on the right page, which is the plan's; run the strict build, which has the
   last word on the result.

   **Uses:** ``core/pagemoves`` for what a plan, a piece and a composed page are and for how
   a line is read, ``core/pages`` for sections, needs, labels and length, and
   ``core/docformat`` for the links and directives of a text.
