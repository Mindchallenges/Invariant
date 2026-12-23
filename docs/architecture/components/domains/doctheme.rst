``domains/doctheme``
====================

.. comp:: ``domains/doctheme``
   :id: COMP_DOMAINS_DOCTHEME
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_047_D5, DEC_ADR_047_D11
   :uses: COMP_CORE_LEVELS, COMP_CORE_NEEDS, COMP_CORE_MANIFEST, COMP_DATA_SCAFFOLD

   **Owns:** the look of a project's documents as files in that project. It writes the
   shipped theme into ``_theme/invariant/``, keeps ``written.json`` with a digest of each
   file, says absent, current, older or changed, names the lines ``conf.py`` lacks, and
   says how each need type is drawn, with colours read from the shipped style sheet.

   **Never does:** edit ``conf.py``; write over a file the project changed unless told to;
   fetch anything; choose a colour (a test holds the style sheet to the token files under
   ``design/``); ask an adapter. Which extensions ``conf.py`` loads is handed in
   (``domains/docs.conf_extensions``).

   **Uses:** ``core/levels``, ``core/needs`` and ``core/manifest`` to find the docs project
   and its types, and the theme in ``data/scaffold``.
