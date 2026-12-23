``domains/leftpage``
====================

.. comp:: ``domains/leftpage``
   :id: COMP_DOMAINS_LEFTPAGE
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_047_D7
   :uses: COMP_CORE_PAGES, COMP_CORE_ITEMS, COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CORE_DOCFORMAT

   **Owns:** what becomes of a page its work items left for a folder of the same docs
   project: the signpost, once every line of the page is shown to be on a new one; the
   ruleset in which each guideline that watched the page watches the new place too; and
   what a person still does, named: a setting with the old path, the list of pages that
   names it, a link written relative to it.

   **Never does:** write a file, move an item (``domains/workitem`` does), or take a path
   out of a rule.

   **Uses:** ``core/pages``, ``core/items``, ``core/guidelines`` (``widen_rule``),
   ``core/rules`` and ``core/docformat``.
