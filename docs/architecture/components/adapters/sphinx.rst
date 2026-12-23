``adapters/sphinx``
===================

.. comp:: ``adapters/sphinx``
   :id: COMP_ADAPTERS_SPHINX
   :part_of: SUB_ADAPTERS

   **Owns:** a project whose own content is a Sphinx project (ADR-015 D1): its
   detection, which skips the docs project's source directory as the engine
   resolved it and handed it in (``docs_srcdir``, ADR-020 D8), never a fixed
   ``docs/``; the content folders it looks in (``HOMES``), which ``init``
   refuses for a new project's docs project; its strict linkcheck test, the
   reading of a Sphinx run (``diagnostics``), coverage declared not
   applicable by name, its runs told as using one core
   (``uses_every_core``, :need:`DEC_ADR_046_I5`), and what a ``conf.py`` says as literals
   (``conf_facts``: its extensions, the settings that narrow a strict build,
   and each ``directive`` of a literal ``needs_types``, which ``init`` names
   to a hand-built sphinx-needs project, BUG_128); whether a ``conf.py``'s
   literal ``exclude_patterns`` keep a folder out of its build
   (``conf_excludes``, ADR-020 D8), which ``store migrate --to repo`` asks
   of a content ``conf.py`` above the docs project, ``None`` when it cannot
   be told; which files its content trees hold (``holds``: ``conf.py``,
   documents, ``_static/``, ``_templates/`` and ``_ext/`` of a root tree,
   everything under any other, never the docs project's), which decides
   whether a packaging-file ecosystem yields to it
   (:need:`DEC_ADR_015_B118`).

   **Never does:** run ``conf.py``; it reads it through ``ast``.
