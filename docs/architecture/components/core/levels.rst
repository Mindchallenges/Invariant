``core/levels``
===============

.. comp:: ``core/levels``
   :id: COMP_CORE_LEVELS
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_047_D1, DEC_ADR_047_D11

   **Owns:** what a level of the documentation is: the question its pages answer, the
   folder they lie in under ``paths.docs``, the need type their subject is written as, the
   kind of drawing that fits and whether a project must have it. It holds the eight levels
   every project starts from, reads the ones a project sets in ``docs.levels`` in their
   place, names every reason such a setting is refused, and says which level a page lies on
   by the first folder of its path.

   **Never does:** read a file or a folder; say whether a page belongs on its level
   (``docs.page_level`` in ``core/rules`` asks where it lies, a reviewer whether it fits);
   write a page or an index (``domains/docpages`` does).

   **Uses:** nothing of invariant's. ``core/manifest`` asks it when settings are loaded,
   and the rules, the assessment, the starter and the page commands ask it for the levels.

   A level is a value object (``domain.value-object``).
