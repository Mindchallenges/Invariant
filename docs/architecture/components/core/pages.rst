``core/pages``
==============

.. comp:: ``core/pages``
   :id: COMP_CORE_PAGES
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_047_D2, DEC_ADR_047_D7, DEC_ADR_047_D11
   :uses: COMP_CORE_DOCFORMAT

   **Owns:** what can be said of one page from its text: how many lines it has and how many
   it may have (``docs.pages.max_lines``), where its sections, its needs and its labels
   begin and end, the text of one section by its heading (``section_text``, in either
   format), and whether it holds one need and nothing else. It also owns the one
   packing of pieces into pages (in order, as many as fit, one that is too long alone) that
   items, decisions and generated pages share, and the signpost an old page becomes: how it
   is written, how it is told from other pages and where it points.

   **Never does:** read or write a file; decide which text goes where or prove a move
   (``core/pagemoves`` and ``core/moveproof`` do); judge a change (``docs.page_size`` in ``core/rules`` does). It
   cuts no Markdown page: of one it measures the length and gives a section.

   **Uses:** ``core/docformat``, whose reader finds the headings and directives.
