``core/errors``
===============

.. comp:: ``core/errors``
   :id: COMP_CORE_ERRORS
   :part_of: SUB_ENGINE

   **Owns:** the error types, each carrying the process exit code it maps to,
   so a shim can tell a gate's refusal from a broken tool (cli.rst,
   "Conventions").

   **Never does:** decide when an error is raised.
