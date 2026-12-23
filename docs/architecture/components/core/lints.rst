``core/lints``
==============

.. comp:: ``core/lints``
   :id: COMP_CORE_LINTS
   :part_of: SUB_ENGINE

   **Owns:** the per-change lint (:need:`ADR-041 <DEC_ADR_041>` D5,
   :need:`DEC_ADR_041_I2`): the ``lint_runs`` record's one shape
   (``lint_record``, the findings as plain ``{path, line, code, message}``
   mappings, an empty list beside a non-zero or missing exit recorded as
   null) and its one reading (``lint_answer``, a ``LintAnswer``: the latest
   run of an ecosystem over the tree in hand, ``pass``, ``fail`` or
   ``missing``, the findings that block because their file is touched and
   the ones only reported, or the exit status where none were read), and
   the fix line it names (``LINT_FIX``); a run's ``hazards``, its command's
   (:need:`DEC_ADR_041_I6`), which fail it as they fail a build.

   **Never does:** run a command, read a tool's output or import an
   adapter; the adapter reads the findings, the domain runs and records,
   the rule names the touched files and signs the tree.
