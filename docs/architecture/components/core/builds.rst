``core/builds``
===============

.. comp:: ``core/builds``
   :id: COMP_CORE_BUILDS
   :part_of: SUB_ENGINE

   **Owns:** the per-change build (:need:`ADR-041 <DEC_ADR_041>` D1,
   :need:`DEC_ADR_041_I1`): which declared ecosystems a command is armed for
   (``arming``, one ``Arming`` value per ecosystem: its key, template,
   provenance and whether a configuration level set it, asked of
   ``core/manifest``; asked by command name, so the lint arms by it too), the
   reason nothing is armed, naming the command (``unarmed_reason``), whether a
   recorded run is over the tree in hand (``over_tree``), the
   ``build_runs`` record's one shape (``build_record``) and its one reading
   (``build_answer``, a ``BuildAnswer``: the latest run of an ecosystem over
   the tree in hand, ``pass``, ``fail`` or ``missing`` with a note), and the
   fix line it names (``BUILD_FIX``).

   **Never does:** run a command, read git or the pipeline record; the
   domain runs and records, the rule reads the evidence and signs the tree.
