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
   (``importing_files``, :need:`DEC_ADR_012_B188`).

   **Never does:** mask (IDEA_038); read ``node_modules`` or a package's
   ``exports``: a specifier that resolves only there is outside the project.
