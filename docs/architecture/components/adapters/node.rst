``adapters/node``
=================

.. comp:: ``adapters/node``
   :id: COMP_ADAPTERS_NODE
   :part_of: SUB_ADAPTERS

   **Owns:** Node and TypeScript's commands and run readings, a secondary
   ecosystem's block (``commands.node.*``, ADR-013), and the ``imports``
   engine for ``.ts``, ``.tsx``, ``.js`` and ``.jsx`` (ADR-032 increment 5,
   :need:`DEC_ADR_032_I5`): ``adapters/node_imports`` lexes a file, reads its
   ``import``, ``export ... from``, ``require`` and ``import()`` specifiers,
   and resolves them through relative paths and the nearest
   ``tsconfig.json``'s ``paths`` and ``baseUrl``; a bare specifier nothing
   resolves is an external reference to its package (``@scope/name`` for a
   scoped one), never a Node builtin (:need:`DEC_ADR_033_I2`); and which JSON
   its tools load code through, so that it is not taken for data
   (``importing_files``, :need:`DEC_ADR_012_B188`). A style sheet's references are
   ``node_styles``'.

   Its commands are Vitest's (:need:`DEC_ADR_045_I2`): a coverage run writes
   Istanbul's JSON summary into the run's own result folder, and the report is
   read from there; a Jest project sets the two commands itself. It joins several
   selectors, reads the closing line of counts of Vitest and of Jest, a total being
   what ran, and names the files that set its tools up (``setup_files``:
   ``package.json``, its lock file, ``tsconfig*.json``, ``*.config.*``). A
   selector and a printed path are read from the project's root, so an app in a
   folder of its own is run with its folder named and not from inside it.

   **Never does:** name the tests that failed: a sweep files such a red as one
   item; mask (IDEA_038); read ``node_modules`` or a package's
   ``exports``: a specifier that resolves only there is outside the project.

.. comp:: ``adapters/node_styles``
   :id: COMP_ADAPTERS_NODE_STYLES
   :part_of: COMP_ADAPTERS_NODE
   :uses: COMP_ADAPTERS_BASE

   **Owns:** the files a ``.css`` sheet brings in: ``@import``, CSS Modules' ``from "…"`` and
   ``url(…)``, looked for beside the sheet (:need:`DEC_ADR_045_I4B`). What leads out of the project
   (a scheme, ``data:``, ``#``, a path from the site's root) is none; a package's sheet is an
   external reference to the package.

   **Never does:** answer for a sheet it cannot read to its end, or for one that names a file
   beside it that is not there; read SCSS or Less.

.. comp:: ``adapters/node_coverage``
   :id: COMP_ADAPTERS_NODE_COVERAGE
   :part_of: COMP_ADAPTERS_NODE

   **Owns:** each file's percentage of lines, read from Istanbul's ``json-summary``, which
   Vitest and Jest both write in one shape. A file with no lines to cover is left out,
   never reported as 100 (:need:`DEC_ADR_045_I2`, BUG_018).

   **Never does:** read the text table beside it.

.. comp:: ``adapters/node_findings``
   :id: COMP_ADAPTERS_NODE_FINDINGS
   :part_of: COMP_ADAPTERS_NODE
   :uses: COMP_ADAPTERS_BASE

   **Owns:** what ``tsc``, ESLint and Next.js's own type check found, read from what they
   printed, in whatever order the project's script runs them. Where a report closes with a
   count, the findings read must come to it (:need:`DEC_ADR_045_I2`).

   **Never does:** call what it cannot read clean: the run's exit status decides then.

.. comp:: ``adapters/node_inert``
   :id: COMP_ADAPTERS_NODE_INERT
   :part_of: COMP_ADAPTERS_NODE

   **Owns:** whether a TypeScript file holds types alone, statement by statement over
   ``node_imports``' lexer: no runner gives such a file a coverage row, and no test can earn
   it one, so the floor asks nothing of it.

   **Never does:** claim a file is inert where any statement might not be.
