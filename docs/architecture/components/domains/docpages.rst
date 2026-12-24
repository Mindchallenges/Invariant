``domains/docpages``
====================

.. comp:: ``domains/docpages``
   :id: COMP_DOMAINS_DOCPAGES
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_047_D4, DEC_ADR_047_D6, DEC_ADR_047_D7, DEC_ADR_047_D11
   :uses: COMP_CORE_LEVELS, COMP_CORE_PAGES, COMP_CORE_PAGEMOVES, COMP_CORE_RECORDCUT, COMP_CORE_MOVEPROOF, COMP_CORE_PAGECHECK, COMP_CORE_NEEDS, COMP_CORE_GUIDELINES, COMP_DOMAINS_DOCS

   **Owns:** what ``invariant docs page new``, ``docs move`` and ``docs decision split`` do
   to a project's files. It writes a new page from its level's pattern and lists it, with
   the level's index when it is the first page there. It reads the old pages and the plan,
   and only after the proof holds writes the new pages, their indexes and the signposts, all
   or nothing. It takes a page that became a signpost out of every list of pages, and
   keeps a page in place where the plan leaves text on it. It has the rules that watched an
   old page watch the new ones too, and refuses a plan that would leave one of them out.
   It also reads one: ``page_text`` is the source of a page by its name, whole or one section
   of it, from inside the documents' folder alone. A question of an agent attaches it.

   **Never does:** decide what a level is, how a page is measured, what of a record leaves
   its page or whether a move is whole (``core/levels``, ``core/pages``, ``core/recordcut``
   and ``core/moveproof`` do); write a decision record's first page (``domains/docs`` does)
   or an item (``domains/workitem`` does); take the docs lock of a store, commit, or run
   the strict build.

   **Uses:** ``core/levels``, ``core/pages``, ``core/pagemoves``, ``core/recordcut``,
   ``core/moveproof``, ``core/needs`` for the docs project and its need types,
   ``core/guidelines`` to widen what a rule watches, and ``domains/docs`` for the levels'
   patterns and the way in.
