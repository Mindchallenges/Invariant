``core/pagecheck``
==================

.. comp:: ``core/pagecheck``
   :id: COMP_CORE_PAGECHECK
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_047_D2, DEC_ADR_047_D3
   :uses: COMP_CORE_PAGES, COMP_CORE_LEVELS, COMP_CORE_NEEDS, COMP_CORE_GUIDELINES, COMP_CORE_MANIFEST

   **Owns:** what a page of the docs project is held to. Where each kind of page lies
   (``DocsHomes``: architecture, decision record, backlog, any other), which page may have
   any length (one decision or item alone, or a page invariant writes), which levels hold a
   page, which still owe one before the two page rules start in a project (``levels_owed``,
   ADR-047 ruling 9), and which page should lie on a level and does not. ``docs.page_size``,
   ``docs.page_level`` and the assessment all ask here, so gate and report cannot disagree.

   **Never does:** give a verdict, compare a page with its base or name the command that
   cuts it (``core/rules`` does); write a file. It reads only the pages it is handed.

   **Uses:** ``core/pages`` (one need alone, signposts), ``core/levels``, ``core/needs`` (the
   source directory, its files, the types), ``core/guidelines`` (the managed marker) and
   ``core/manifest`` (how a path is spelled). ``DocsHomes`` is a ``domain.value-object``.
